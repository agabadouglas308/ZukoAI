import importlib
import config

importlib.reload(config)
print("Config attributes after reload:", dir(config))
