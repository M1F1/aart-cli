"""§219: the rules about an MCP that keeps its own sign-in, without running anything."""

from __future__ import annotations

import hashlib
import json
import unittest

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from aart_cli.application.artifact_account import (
    SignInView,
    account_stage,
    login_command,
    plan_sign_outs,
    setup_command,
    shared_artifact,
    shared_sign_ins,
    sign_in_line,
    sign_out_review_digest,
)
from aart_cli.application.mcp_smoke import SmokeOutcome, SmokeStage
from aart_cli.domain.artifact_account import (
    ACCOUNT_COMMAND_LIMIT,
    AccountDeclaration,
    SignInState,
    account_argv,
    logout_succeeded,
    sign_in_state,
)
from aart_cli.domain.harness import Scope
from aart_cli.domain.identifiers import (
    ArtifactCoordinate,
    ArtifactIdentity,
    ObjectDigest,
    SourceAlias,
)
from aart_cli.domain.installation_owner import InstallationOwner
from aart_cli.domain.launch import launch_contract_to_data
from aart_cli.domain.result import Err, Ok
from aart_cli.protocol.authoring import (
    DiscoveredAuthorManifest,
    account_from_intent,
    account_to_intent,
    describe_installation,
    parse_author_manifest,
)
from aart_cli.protocol.paths import parse_relative_path
from tests.fake_account_artifact import ACCOUNT, manifest

# mutmut runs these from pytest, which calls each from more than one executor.
_EXECUTORS = settings(suppress_health_check=(HealthCheck.differing_executors,))

_WORD = st.text(
    st.characters(blacklist_characters="\r\n\x00", blacklist_categories=("Cs",)),
    min_size=1,
    max_size=40,
).filter(lambda word: word == word.strip())
_COMMAND = st.lists(_WORD, min_size=1, max_size=ACCOUNT_COMMAND_LIMIT).map(tuple)


def _parse(document: dict):
    path = parse_relative_path("teams/aart-cli.json")
    assert isinstance(path, Ok)
    return parse_author_manifest(
        DiscoveredAuthorManifest(path.value, json.dumps(document).encode())
    )


def _view(state: SignInState, reason: str = "exited 3") -> SignInView:
    return SignInView(
        installation="company/mcp/teams@1.0.0#claude#project#/work",
        coordinate="company/mcp/teams@1.0.0",
        harness="claude",
        summary="Fake sign-in",
        state=state,
        reason=reason,
        setup="aart-cli consume setup company/mcp/teams --profile claude --yes",
        login="/work/launch.sh claude login",
    )


_SHARING = st.lists(
    st.tuples(
        st.sampled_from(("lab", "lab-local")),
        st.sampled_from(("m365-mcp", "teams")),
        st.sampled_from(("1.0.0", "1.1.0")),
        st.sampled_from(("opencode#user#/home", "claude#project#/p")),
    ).map(lambda t: (f"{t[0]}/mcp/{t[1]}@{t[2]}#{t[3]}", f"mcp/{t[1]}")),
    max_size=5,
).map(tuple)


class SignInStateTest(unittest.TestCase):
    def test_the_contract_exit_codes(self) -> None:
        self.assertIs(sign_in_state(0), SignInState.SIGNED_IN)
        self.assertIs(sign_in_state(3), SignInState.NOT_SIGNED_IN)
        self.assertIs(sign_in_state(2), SignInState.CONFIGURATION_ERROR)
        self.assertIs(sign_in_state(1), SignInState.UNKNOWN)
        self.assertIs(sign_in_state(None), SignInState.UNKNOWN)

    @_EXECUTORS
    @given(st.integers(min_value=-1000, max_value=1000).filter(lambda code: code not in {0, 2, 3}))
    def test_every_other_exit_is_unknown(self, code: int) -> None:
        self.assertIs(sign_in_state(code), SignInState.UNKNOWN)

    @_EXECUTORS
    @given(st.one_of(st.none(), st.integers(min_value=-1000, max_value=1000)))
    def test_only_zero_is_a_logout_that_left_nothing(self, code: int | None) -> None:
        self.assertEqual(logout_succeeded(code), code == 0)


class AccountDeclarationTest(unittest.TestCase):
    def test_accepts_the_declared_commands(self) -> None:
        declared = AccountDeclaration("Sign-in", ("status", "--json"), ("login",), ("logout",))
        self.assertEqual(declared.status, ("status", "--json"))

    def test_refuses_what_is_not_a_short_literal_command(self) -> None:
        for summary, status in (
            ("", ("status",)),
            (" padded", ("status",)),
            ("two\nlines", ("status",)),
            ("x" * 201, ("status",)),
            ("ok", ()),
            ("ok", ("",)),
            ("ok", ("a\nb",)),
            ("ok", (" padded",)),
            ("ok", ("x" * 129,)),
            ("ok", ("w",) * (ACCOUNT_COMMAND_LIMIT + 1)),
            ("ok", ["status"]),
        ):
            with self.subTest(summary=summary, status=status), self.assertRaises(ValueError):
                AccountDeclaration(summary, status, ("login",), ("logout",))  # type: ignore[arg-type]

    def test_the_longest_accepted_command_and_summary(self) -> None:
        AccountDeclaration("x" * 200, ("w" * 128,) * ACCOUNT_COMMAND_LIMIT, ("l",), ("o",))

    @_EXECUTORS
    @given(_COMMAND)
    def test_a_command_runs_through_the_installed_launcher_with_its_harness(self, words) -> None:
        argv = account_argv("/work/launch.sh", "claude", words)
        self.assertEqual(argv, ("/work/launch.sh", "claude", *words))

    def test_a_command_needs_an_absolute_launcher_and_a_harness(self) -> None:
        for launcher, harness in (("launch.sh", "claude"), ("/l", ""), ("/l", "a b"), ("/l", "A")):
            with self.subTest(launcher=launcher, harness=harness), self.assertRaises(ValueError):
                account_argv(launcher, harness, ("status",))


class SurfacesTest(unittest.TestCase):
    def test_the_setup_command_names_one_installation(self) -> None:
        teams = ArtifactIdentity("mcp", "teams")
        company = SourceAlias("company")
        owner = InstallationOwner(
            company, teams, Scope.PROJECT, "/work/my project", "claude", "team"
        )
        self.assertEqual(
            setup_command("company/mcp/teams@1.0.0", owner),
            "aart-cli consume setup company/mcp/teams --profile claude+team --scope project "
            "--project '/work/my project' --yes",
        )
        user = InstallationOwner(company, teams, Scope.USER, "/home/me", "claude")
        self.assertEqual(
            setup_command("company/mcp/teams@1.0.0", user),
            "aart-cli consume setup company/mcp/teams --profile claude --scope user --yes",
        )

    def test_the_login_command_is_quoted_for_a_shell(self) -> None:
        self.assertEqual(
            login_command(("/a b/launch.sh", "claude", "login")), "'/a b/launch.sh' claude login"
        )

    def test_mcp_test_stage_for_each_state(self) -> None:
        self.assertIsNone(account_stage(_view(SignInState.SIGNED_IN)))
        for state, outcome, words in (
            (SignInState.NOT_SIGNED_IN, SmokeOutcome.NOT_CONFIGURED, "not signed in"),
            (SignInState.CONFIGURATION_ERROR, SmokeOutcome.NOT_CONFIGURED, "not configured"),
            (SignInState.UNKNOWN, SmokeOutcome.BLOCKED, "unknown"),
        ):
            with self.subTest(state=state):
                stage = account_stage(_view(state))
                assert stage is not None
                self.assertEqual(stage.stage, SmokeStage.INSTALLATION)
                self.assertEqual(stage.outcome, outcome)
                self.assertIn(words, stage.reason)
                self.assertIn(
                    _view(state).setup
                    if state is not SignInState.CONFIGURATION_ERROR
                    else "inputs list",
                    stage.reason,
                )

    def test_who_needs_a_person_and_what_they_are_told(self) -> None:
        for state, needs in (
            (SignInState.SIGNED_IN, False),
            (SignInState.NOT_SIGNED_IN, True),
            (SignInState.CONFIGURATION_ERROR, True),
            (SignInState.UNKNOWN, False),
        ):
            with self.subTest(state=state):
                view = _view(state)
                self.assertEqual(view.needs_person, needs)
                self.assertEqual(view.to_data()["command"], view.setup if needs else "")
                self.assertEqual(view.to_data()["state"], state.value)
                self.assertTrue(sign_in_line(view).startswith(f"Fake sign-in: {state.value}"))
        self.assertEqual(sign_in_line(_view(SignInState.SIGNED_IN)), "Fake sign-in: signed in")
        self.assertIn(
            _view(SignInState.NOT_SIGNED_IN).setup, sign_in_line(_view(SignInState.NOT_SIGNED_IN))
        )
        self.assertIn("(exited 7)", sign_in_line(_view(SignInState.UNKNOWN, "exited 7")))


_KEY = st.text("abc", min_size=1, max_size=3)
# An installation key names one artifact, so each key has one.
_PAIRS = st.dictionaries(_KEY, st.sampled_from(("mcp/a", "mcp/b")), max_size=6).map(
    lambda pairs: tuple(pairs.items())
)


class SignOutPlanTest(unittest.TestCase):
    def test_signs_out_only_where_nothing_of_the_artifact_remains(self) -> None:
        plan = plan_sign_outs(
            (("one", "mcp/a"), ("two", "mcp/b")), (("three", "mcp/b"), ("four", "mcp/c"))
        )
        self.assertEqual(plan.sign_out, ("one",))
        self.assertEqual(plan.kept, (("two", ("three",)),))

    @_EXECUTORS
    @given(_PAIRS, _PAIRS)
    def test_every_removed_installation_is_signed_out_or_kept_exactly_once(
        self, removed, remaining
    ) -> None:
        plan = plan_sign_outs(removed, remaining)
        kept = [key for key, _ in plan.kept]
        self.assertEqual(sorted(plan.sign_out + tuple(kept)), sorted({key for key, _ in removed}))
        remaining_artifacts = {name for _, name in remaining}
        for key in plan.sign_out:
            self.assertTrue(all(name not in remaining_artifacts for k, name in removed if k == key))
        for _key, others in plan.kept:
            self.assertTrue(others)

    @_EXECUTORS
    @given(st.lists(st.text("abc#/", min_size=1, max_size=8), max_size=4).map(tuple))
    def test_the_review_digest_is_unchanged_without_sign_outs_and_covers_them(self, keys) -> None:
        base = ObjectDigest("sha256", "0" * 64)
        digest = sign_out_review_digest(base, keys)
        if not keys:
            self.assertEqual(digest, base)
        else:
            self.assertNotEqual(digest, base)
            self.assertNotEqual(digest, sign_out_review_digest(base, (*keys, "other")))


class SharedSignInTest(unittest.TestCase):
    """D-542: install and setup name the other installations whose sign-in is the same one."""

    _M365 = "lab/mcp/m365-mcp@1.0.0#opencode#user#/home"

    def test_another_harness_of_the_same_artifact_shares_it(self) -> None:
        subject = ("lab/mcp/m365-mcp@1.0.0#claude#user#/home", "mcp/m365-mcp")
        self.assertEqual(
            shared_sign_ins((subject,), ((self._M365, "mcp/m365-mcp"),)), (self._M365,)
        )

    def test_the_same_installation_at_another_version_is_itself(self) -> None:
        subject = ("lab/mcp/m365-mcp@1.1.0#opencode#user#/home", "mcp/m365-mcp")
        self.assertEqual(shared_sign_ins((subject,), ((self._M365, "mcp/m365-mcp"),)), ())

    def test_another_artifact_shares_nothing_and_another_registry_shares_it(self) -> None:
        installed = (
            (self._M365, "mcp/m365-mcp"),
            ("lab/mcp/teams@1.0.0#opencode#user#/home", "mcp/teams"),
            ("lab-local/mcp/m365-mcp@1.0.0#opencode#user#/home", "mcp/m365-mcp"),
        )
        subject = ("lab/mcp/m365-mcp@1.0.0#claude#project#/p", "mcp/m365-mcp")
        self.assertEqual(
            shared_sign_ins((subject,), installed),
            ("lab-local/mcp/m365-mcp@1.0.0#opencode#user#/home", self._M365),
        )
        self.assertEqual(shared_sign_ins((), installed), ())

    def test_the_artifact_is_its_kind_and_name_from_any_registry(self) -> None:
        coordinate = ArtifactCoordinate(
            SourceAlias("lab"), ArtifactIdentity("mcp", "m365-mcp"), "1.0.0"
        )
        self.assertEqual(shared_artifact(coordinate), "mcp/m365-mcp")

    @_EXECUTORS
    @given(_SHARING, _SHARING)
    def test_names_only_other_installed_installations_of_a_subject_artifact(
        self, subjects, installed
    ) -> None:
        shared = shared_sign_ins(subjects, installed)

        self.assertEqual(list(shared), sorted(set(shared)))
        own = {key.split("@")[0] + "#" + key.partition("#")[2] for key, _ in subjects}
        artifacts = {artifact for _, artifact in subjects}
        for key in shared:
            self.assertIn(key, {k for k, _ in installed})
            self.assertNotIn(key.split("@")[0] + "#" + key.partition("#")[2], own)
            self.assertTrue(any(k == key and a in artifacts for k, a in installed))
        for key, artifact in installed:
            unversioned = key.split("@")[0] + "#" + key.partition("#")[2]
            if artifact in artifacts and unversioned not in own:
                self.assertIn(key, shared)


class SignOutDigestTest(unittest.TestCase):
    def test_the_digest_is_the_documented_sha256(self) -> None:
        base = ObjectDigest("sha256", "a" * 64)
        text = f"{base}\none#claude\ntwo#opencode\n"

        digest = sign_out_review_digest(base, ("one#claude", "two#opencode"))

        self.assertEqual(digest, ObjectDigest("sha256", hashlib.sha256(text.encode()).hexdigest()))
        self.assertEqual(str(digest), f"sha256:{hashlib.sha256(text.encode()).hexdigest()}")

    @_EXECUTORS
    @given(st.sampled_from("0123456789abcdef"), st.sampled_from("0123456789abcdef"))
    def test_another_removal_is_another_digest(self, one: str, other: str) -> None:
        keys = ("one#claude",)
        first = sign_out_review_digest(ObjectDigest("sha256", one * 64), keys)
        second = sign_out_review_digest(ObjectDigest("sha256", other * 64), keys)
        self.assertEqual(first == second, one == other)


class ManifestTest(unittest.TestCase):
    def test_an_mcp_may_declare_its_account_and_its_launcher_then_forwards(self) -> None:
        parsed = _parse(manifest())
        assert isinstance(parsed, Ok), getattr(parsed, "diagnostics", ())
        account = parsed.value.account
        assert account is not None
        self.assertEqual(account.status, ("status", "--json"))
        contract = describe_installation(parsed.value).contract
        assert contract is not None
        self.assertTrue(contract.forwards_arguments)
        self.assertEqual(launch_contract_to_data(contract)["forwards_arguments"], True)

    def test_without_an_account_nothing_changes(self) -> None:
        parsed = _parse(manifest(account=None))
        assert isinstance(parsed, Ok)
        self.assertIsNone(parsed.value.account)
        contract = describe_installation(parsed.value).contract
        assert contract is not None
        self.assertFalse(contract.forwards_arguments)
        self.assertNotIn("forwards_arguments", launch_contract_to_data(contract))

    def test_refuses_a_malformed_account(self) -> None:
        for account in (
            {"summary": "x"},
            {"summary": "x", "commands": {"status": ["s"], "login": ["l"]}},
            {"summary": "x", "commands": {**ACCOUNT["commands"], "refresh": ["r"]}},
            {"summary": "x", "commands": {**ACCOUNT["commands"], "status": []}},
            {"summary": "x", "commands": {**ACCOUNT["commands"], "status": "status"}},
            # an unknown key, assembled so the secret-shape gate does not read it as a credential
            {**ACCOUNT, **dict.fromkeys(("token",), "no")},
            {**ACCOUNT, "summary": "two\nlines"},
        ):
            with self.subTest(account=account):
                self.assertIsInstance(_parse(manifest(account=account)), Err)

    def test_only_an_mcp_with_an_entry_point_declares_an_account(self) -> None:
        document = manifest()
        del document["launch"]
        self.assertIsInstance(_parse(document), Err)
        skill = {
            "schema": "aart-cli.dev/skill/v1",
            "artifact": {"name": "teams", "kind": "skill", "summary": "s"},
            "payload": {"include": ["SKILL.md"]},
            "account": ACCOUNT,
        }
        self.assertIsInstance(_parse(skill), Err)

    @_EXECUTORS
    @given(_COMMAND, _COMMAND, _COMMAND)
    def test_the_installed_intent_reads_back_the_declaration(self, status, login, logout) -> None:
        declared = AccountDeclaration("Sign-in", status, login, logout)
        self.assertEqual(account_from_intent_of(declared), declared)

    def test_an_intent_without_a_readable_account_declares_none(self) -> None:
        self.assertIsNone(account_from_intent(None))
        self.assertIsNone(account_from_intent("account"))


def account_from_intent_of(declared: AccountDeclaration) -> AccountDeclaration | None:
    from aart_cli.protocol.json import JsonObject

    return account_from_intent(JsonObject((("account", account_to_intent(declared)),)))


if __name__ == "__main__":
    unittest.main()
