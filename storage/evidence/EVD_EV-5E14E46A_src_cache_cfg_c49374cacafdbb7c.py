class CacheSettings:
    TTL_SECONDS = 3600
    MAX_ENTRIES = 500

    def compute_bucket(self, key: str, shards: int = 8) -> int:
        total = 0
        for ch in key:
            total = (total * 31 + ord(ch)) % shards
        return total
