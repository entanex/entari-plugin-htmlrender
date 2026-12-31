"""Strict JSON Schema-aligned argument validators with JSON Pointer paths."""

from __future__ import annotations

from collections.abc import Mapping
import math
import re
from typing import Literal, TypeAlias, cast

from entari_plugin_htmlrender.tools.errors import invalid_arguments

ThemeOption: TypeAlias = Literal["auto", "light", "dark"]

HEX_COLOR_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")
ASSET_ID_PATTERN = re.compile(r"^asset_[A-Za-z0-9_-]{1,64}$")
NODE_ID_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,31}$")

VALID_THEMES = ("auto", "light", "dark")
VALID_TONES = ("normal", "accent", "positive", "warning", "negative")


def join_pointer(base: str, segment: str | int) -> str:
    escaped = str(segment).replace("~", "~0").replace("/", "~1")
    return f"{base}/{escaped}"


def require_mapping(value: object, *, path: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise invalid_arguments("此处需要一个 JSON 对象。", path=path)
    for k in value:
        if not isinstance(k, str):
            raise invalid_arguments("对象的键必须为字符串。", path=path)
    return cast("Mapping[str, object]", value)


def reject_unknown_keys(
    obj: Mapping[str, object],
    allowed: frozenset[str],
    *,
    path: str,
) -> None:
    for key in obj:
        if key not in allowed:
            raise invalid_arguments(
                f"不支持的未知字段 {key!r}，请移除后重试。",
                path=join_pointer(path, key),
            )


def require_str(
    obj: Mapping[str, object],
    key: str,
    *,
    path: str,
    min_length: int = 1,
    max_length: int = 500,
    pattern: re.Pattern[str] | None = None,
    pattern_hint: str | None = None,
) -> str:
    field_path = join_pointer(path, key)
    if key not in obj:
        raise invalid_arguments(f"缺少必填字段 {key!r}。", path=field_path)
    return validate_str_value(
        obj[key],
        path=field_path,
        min_length=min_length,
        max_length=max_length,
        pattern=pattern,
        pattern_hint=pattern_hint,
    )


def optional_str(
    obj: Mapping[str, object],
    key: str,
    *,
    path: str,
    min_length: int = 1,
    max_length: int = 500,
    pattern: re.Pattern[str] | None = None,
    pattern_hint: str | None = None,
) -> str | None:
    if key not in obj:
        return None
    field_path = join_pointer(path, key)
    return validate_str_value(
        obj[key],
        path=field_path,
        min_length=min_length,
        max_length=max_length,
        pattern=pattern,
        pattern_hint=pattern_hint,
    )


def validate_str_value(
    value: object,
    *,
    path: str,
    min_length: int = 1,
    max_length: int = 500,
    pattern: re.Pattern[str] | None = None,
    pattern_hint: str | None = None,
) -> str:
    if not isinstance(value, str):
        raise invalid_arguments("此处需要字符串。", path=path)
    if len(value) < min_length:
        raise invalid_arguments(f"字符串长度不能少于 {min_length} 个字符。", path=path)
    if len(value) > max_length:
        raise invalid_arguments(
            f"字符串长度不能超过 {max_length} 个字符（当前 {len(value)}）。",
            path=path,
        )
    if pattern is not None and not pattern.fullmatch(value):
        hint = pattern_hint or "格式不符合要求。"
        raise invalid_arguments(hint, path=path)
    return value


def require_int(
    obj: Mapping[str, object],
    key: str,
    *,
    path: str,
    minimum: int,
    maximum: int,
) -> int:
    field_path = join_pointer(path, key)
    if key not in obj:
        raise invalid_arguments(f"缺少必填整数字段 {key!r}。", path=field_path)
    return validate_int_value(
        obj[key], path=field_path, minimum=minimum, maximum=maximum
    )


def optional_int(
    obj: Mapping[str, object],
    key: str,
    *,
    path: str,
    minimum: int,
    maximum: int,
    default: int,
) -> int:
    if key not in obj:
        return default
    return validate_int_value(
        obj[key],
        path=join_pointer(path, key),
        minimum=minimum,
        maximum=maximum,
    )


def validate_int_value(
    value: object,
    *,
    path: str,
    minimum: int,
    maximum: int,
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise invalid_arguments("此处需要整数。", path=path)
    if value < minimum or value > maximum:
        raise invalid_arguments(
            f"数值必须在 {minimum} 到 {maximum} 之间（当前 {value}）。",
            path=path,
        )
    return value


def validate_number_value(
    value: object,
    *,
    path: str,
    minimum: float = -1_000_000_000_000.0,
    maximum: float = 1_000_000_000_000.0,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise invalid_arguments("此处需要有限数字，不能为 null 或非数字。", path=path)
    num = float(value)
    if not math.isfinite(num):
        raise invalid_arguments("数值必须有限，禁止 NaN 或无穷大。", path=path)
    if num < minimum or num > maximum:
        raise invalid_arguments(f"数值超出允许范围 [{minimum}, {maximum}]。", path=path)
    return num


def optional_bool(
    obj: Mapping[str, object],
    key: str,
    *,
    path: str,
    default: bool = False,
) -> bool:
    if key not in obj:
        return default
    val = obj[key]
    if not isinstance(val, bool):
        raise invalid_arguments(
            "此处需要布尔值 (true/false)。", path=join_pointer(path, key)
        )
    return val


def require_list(
    obj: Mapping[str, object],
    key: str,
    *,
    path: str,
    min_items: int,
    max_items: int,
) -> list[object]:
    field_path = join_pointer(path, key)
    if key not in obj:
        raise invalid_arguments(f"缺少必填数组字段 {key!r}。", path=field_path)
    val = obj[key]
    if not isinstance(val, list):
        raise invalid_arguments("此处需要数组。", path=field_path)
    if len(val) < min_items:
        raise invalid_arguments(
            f"数组元素不能少于 {min_items} 项（当前 {len(val)}）。", path=field_path
        )
    if len(val) > max_items:
        raise invalid_arguments(
            f"数组元素不能超过 {max_items} 项（当前 {len(val)}）。", path=field_path
        )
    return cast("list[object]", val)


def require_enum(
    obj: Mapping[str, object],
    key: str,
    allowed: tuple[str, ...],
    *,
    path: str,
) -> str:
    field_path = join_pointer(path, key)
    if key not in obj:
        raise invalid_arguments(f"缺少必填字段 {key!r}。", path=field_path)
    val = obj[key]
    if not isinstance(val, str) or val not in allowed:
        opts = ", ".join(allowed)
        raise invalid_arguments(f"取值必须为 {opts} 之一。", path=field_path)
    return val


def optional_enum(
    obj: Mapping[str, object],
    key: str,
    allowed: tuple[str, ...],
    *,
    path: str,
    default: str,
) -> str:
    if key not in obj:
        return default
    return require_enum(obj, key, allowed, path=path)


def optional_theme(obj: Mapping[str, object], *, path: str = "") -> ThemeOption:
    return cast(
        "ThemeOption",
        optional_enum(obj, "theme", VALID_THEMES, path=path, default="auto"),
    )


__all__ = [
    "ASSET_ID_PATTERN",
    "HEX_COLOR_PATTERN",
    "NODE_ID_PATTERN",
    "VALID_THEMES",
    "VALID_TONES",
    "ThemeOption",
    "join_pointer",
    "optional_bool",
    "optional_enum",
    "optional_int",
    "optional_str",
    "optional_theme",
    "reject_unknown_keys",
    "require_enum",
    "require_int",
    "require_list",
    "require_mapping",
    "require_str",
    "validate_int_value",
    "validate_number_value",
    "validate_str_value",
]
