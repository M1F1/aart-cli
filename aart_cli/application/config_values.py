"""What each configuration value of an installation is, for `consume install` and `update` (§220).

A value is the artifact's default, a change from it, or empty with the meaning the artifact gives
that. This is read off the composed input form, per installation, so two installations holding
different values are each said. Credentials are never here.
"""

from __future__ import annotations

from dataclasses import dataclass

from aart_cli.domain.inputs import (
    ConfigInput,
    SecretProviderReference,
    config_value_data,
    config_value_text,
)

from .installation_inputs import InstallationInputComposition, artifact_answer_key

__all__ = [
    "ArtifactConfigValue",
    "config_value_lines",
    "config_values_to_data",
    "installation_config_values",
]


@dataclass(frozen=True, slots=True)
class ArtifactConfigValue:
    artifact: str
    input: str
    #: None where the installation holds nothing: it then runs with the default, or is empty,
    #: which is said only with `empty_means`.
    value: str | None
    default: str | None
    empty_means: str | None
    #: Named only where installations of one artifact hold different values.
    installation: str = ""


def installation_config_values(
    composition: InstallationInputComposition,
) -> tuple[ArtifactConfigValue, ...]:
    """Each artifact's values once, or once per installation where those differ."""

    found: dict[tuple[str, str], list[tuple[str, ArtifactConfigValue]]] = {}
    for field in composition.fields:
        declared = field.input
        if not isinstance(declared, ConfigInput):
            continue
        value = next(
            (
                source.value
                for source in composition.sources_for(field.owner)
                if source.input == declared.id and not isinstance(source, SecretProviderReference)
            ),
            None,
        )
        empty_means = None if declared.guidance is None else declared.guidance.empty_means
        if value is None and declared.default is None and empty_means is None:
            continue
        artifact = artifact_answer_key(field.owner)
        found.setdefault((artifact, declared.id.value), []).append(
            (
                f"{field.owner.label}/{field.owner.scope.value}",
                ArtifactConfigValue(
                    artifact, declared.id.value, value, declared.default, empty_means
                ),
            )
        )
    values: list[ArtifactConfigValue] = []
    for _, held in sorted(found.items()):
        if len({item for _, item in held}) == 1:
            values.append(held[0][1])
        else:
            values.extend(
                ArtifactConfigValue(
                    item.artifact,
                    item.input,
                    item.value,
                    item.default,
                    item.empty_means,
                    installation,
                )
                for installation, item in held
            )
    return tuple(values)


def config_value_lines(values: tuple[ArtifactConfigValue, ...]) -> tuple[str, ...]:
    if not values:
        return ()
    return (
        "Configuration:",
        *(
            f"  {item.artifact}: {item.input} = "
            f"{config_value_text(item.value, item.default, item.empty_means)}"
            + (f" [{item.installation}]" if item.installation else "")
            for item in values
        ),
    )


def config_values_to_data(values: tuple[ArtifactConfigValue, ...]) -> list[dict[str, object]]:
    return [
        {
            "artifact": item.artifact,
            "input": item.input,
            "value": item.value,
            **config_value_data(item.value, item.default, item.empty_means),
            **({"installation": item.installation} if item.installation else {}),
        }
        for item in values
    ]
