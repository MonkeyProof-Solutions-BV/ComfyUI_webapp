from comfy_api.latest import io, ComfyExtension


class WebApp_API(ComfyExtension):
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        from . import extra_nodes
        from .webapp_api import NODES_DICT

        return list(NODES_DICT.values())


# can be declared async or not, both will work
async def comfy_entrypoint() -> WebApp_API:
    return WebApp_API()


WEB_DIRECTORY = "./js"
__all__ = ["WEB_DIRECTORY"]
