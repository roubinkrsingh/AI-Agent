from __future__ import annotations

from typing import Any, Optional, Union


class AthenaNormalizationError(ValueError):
    pass


def normalize_athena_result(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return _normalize_row_objects(payload)

    if not isinstance(payload, dict):
        raise AthenaNormalizationError("Athena result must be a list or JSON object.")

    if isinstance(payload.get("rows"), list):
        return _normalize_row_objects(payload["rows"])

    result_set = payload.get("ResultSet") or payload.get("resultSet")
    if isinstance(result_set, dict):
        return _normalize_aws_athena_result_set(result_set)

    raise AthenaNormalizationError(
        "Unsupported Athena result shape. Provide either rows[] or an AWS Athena ResultSet payload."
    )


def infer_chart_title(data: list[dict[str, Any]], chart_type: str) -> str:
    if not data:
        return f"{chart_type.title()} chart"

    keys = list(data[0].keys())
    categorical = [key for key in keys if any(isinstance(row.get(key), str) for row in data)]
    numeric = [key for key in keys if any(isinstance(row.get(key), (int, float)) for row in data)]

    if categorical and numeric:
        return f"{numeric[0].replace('_', ' ').title()} by {categorical[0].replace('_', ' ').title()}"

    if keys:
        return f"{chart_type.title()} chart for {keys[0].replace('_', ' ').title()}"

    return f"{chart_type.title()} chart"


def summarize_dataset(data: list[dict[str, Any]], sample_size: int = 5) -> dict[str, Any]:
    if not data:
        return {"columns": [], "sampleRows": [], "rowCount": 0}

    columns = []
    for key in data[0].keys():
        sample_value = next((row.get(key) for row in data if row.get(key) is not None), None)
        columns.append(
            {
                "name": key,
                "inferredType": _infer_python_type(sample_value),
            }
        )

    return {
        "columns": columns,
        "sampleRows": data[:sample_size],
        "rowCount": len(data),
    }


def _normalize_row_objects(rows: list[Any]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise AthenaNormalizationError(f"Row {index} is not a JSON object.")
        normalized.append({key: _coerce_scalar(value) for key, value in row.items()})

    if not normalized:
        raise AthenaNormalizationError("Athena result did not contain any rows.")

    return normalized


def _normalize_aws_athena_result_set(result_set: dict[str, Any]) -> list[dict[str, Any]]:
    metadata = result_set.get("ResultSetMetadata", {})
    column_info = metadata.get("ColumnInfo", [])
    columns = [column.get("Name") for column in column_info if column.get("Name")]
    type_lookup = {column.get("Name"): column.get("Type") for column in column_info if column.get("Name")}

    rows = result_set.get("Rows", [])
    if not rows:
        raise AthenaNormalizationError("Athena ResultSet.Rows was empty.")

    if not columns:
        header_values = _extract_row_values(rows[0])
        columns = [str(value) for value in header_values]
        data_rows = rows[1:]
    else:
        first_row = _extract_row_values(rows[0])
        data_rows = rows[1:] if first_row == columns else rows

    normalized: list[dict[str, Any]] = []
    for row in data_rows:
        values = _extract_row_values(row)
        record: dict[str, Any] = {}
        for index, column in enumerate(columns):
            raw_value = values[index] if index < len(values) else None
            record[column] = _coerce_scalar(raw_value, athena_type=type_lookup.get(column))
        normalized.append(record)

    if not normalized:
        raise AthenaNormalizationError("No data rows were found after parsing the Athena ResultSet.")

    return normalized


def _extract_row_values(row: dict[str, Any]) -> list[Any]:
    values = []
    for cell in row.get("Data", []):
        if not isinstance(cell, dict):
            values.append(None)
            continue
        values.append(cell.get("VarCharValue"))
    return values


def _coerce_scalar(value: Any, athena_type: Optional[str] = None) -> Any:
    if value is None:
        return None

    if isinstance(value, (int, float, bool)):
        return value

    if isinstance(value, str):
        text = value.strip()
        if text == "":
            return ""

        lowered = text.lower()
        if lowered in {"true", "false"}:
            return lowered == "true"

        numeric_types = {
            "tinyint",
            "smallint",
            "integer",
            "int",
            "bigint",
            "float",
            "double",
            "real",
            "decimal",
        }
        if athena_type in numeric_types:
            return _to_number(text)

        guessed = _maybe_number(text)
        return guessed if guessed is not None else text

    return value


def _maybe_number(value: str) -> Optional[Union[int, float]]:
    try:
        if "." not in value and "e" not in value.lower():
            return int(value)
        return float(value)
    except ValueError:
        return None


def _to_number(value: str) -> Union[int, float, str]:
    parsed = _maybe_number(value)
    return parsed if parsed is not None else value


def _infer_python_type(value: Any) -> str:
    if value is None:
        return "unknown"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "string"
