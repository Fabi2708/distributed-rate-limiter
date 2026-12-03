from app.redis_client import redis_client
import os

class RedisStorage:
    def __init__(self,ttl_seconds=1800):
        self.redis = redis_client
        self.ttl_seconds = ttl_seconds
        script_path = os.path.join(
            os.path.dirname(__file__),
            "scripts",
            "token_bucket.lua"
        )

        with open(script_path, "r") as file:
            lua_script = file.read()

        self.allow_script = self.redis.register_script(lua_script)

    def allow_request(self,client_ip):
        redis_key = f"rate_limit:{client_ip}"

        result = self.allow_script(
            keys=[redis_key],
            args=[self.ttl_seconds],
            client=self.redis
        )

        return bool(result)
        