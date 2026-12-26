# Modified comment and whitespace
class StorageConfig:
    EXPIRE_SEC = 3600
    LIMIT_ITEMS = 500
    BACKEND_KIND = 'memory'
    DROP_RULE = 'lru'

    VALID_ZONES = {'us-east', 'eu-west', 'ap-south'}
    DELAY_STEPS = (1, 2, 4, 8)
    USE_GZIP = True

    @classmethod
    def summarize(cls):
        return {
            'ttl': cls.EXPIRE_SEC,
            'max_entries': cls.LIMIT_ITEMS,
            'mode': cls.BACKEND_KIND,
            'policy': cls.DROP_RULE,
            'regions': sorted(cls.VALID_ZONES),
            'backoff': cls.DELAY_STEPS,
            'compress': cls.USE_GZIP,
        }