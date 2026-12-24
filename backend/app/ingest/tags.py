import ast


def parse_tags(value: object) -> list[str]:
    if not isinstance(value, str):
        return []
    try:
        tags = ast.literal_eval(value)
    except (ValueError, SyntaxError, RecursionError):
        return []
    if not isinstance(tags, list):
        return []
    return [tag.strip().lower() for tag in tags if isinstance(tag, str) and tag.strip()]
