import hashlib

HELD_OUT_BELOW = 2**64 // 10


def split_of(swipe_id):
    digest = hashlib.sha256(f"copium-split-v1:{swipe_id}".encode()).digest()
    return "held_out" if int.from_bytes(digest[:8], "big") < HELD_OUT_BELOW else "train"
