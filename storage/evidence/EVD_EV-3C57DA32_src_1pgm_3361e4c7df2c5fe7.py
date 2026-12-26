class CacheSettings:
    TTL_SECONDS = 3600
    MAX_ENTRIES = 500
    STORAGE_MODE = 'memory'
    EVICTION_POLICY = 'lru'

    ALLOWED_REGIONS = {'us-east', 'eu-west', 'ap-south'}
    RETRY_BACKOFF = (1, 2, 4, 8)
    ENABLE_COMPRESSION = True

    @classmethod
    def describe(cls):
        return {
            'ttl': cls.TTL_SECONDS,
            'max_entries': cls.MAX_ENTRIES,
            'mode': cls.STORAGE_MODE,
            'policy': cls.EVICTION_POLICY,
            'regions': sorted(cls.ALLOWED_REGIONS),
            'backoff': cls.RETRY_BACKOFF,
            'compress': cls.ENABLE_COMPRESSION,
        }
