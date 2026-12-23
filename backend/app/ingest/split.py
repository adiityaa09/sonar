from hashlib import sha256
from typing import Literal


def split_for(source_id: int) -> Literal["train", "test"]:
    # Python's built-in string hash changes between interpreter runs.
    digest = sha256(str(source_id).encode("ascii")).digest()
    return "test" if int.from_bytes(digest, "big") % 5 == 0 else "train"
