import itertools
import math
import random


from comfy_api.latest import io


from .webapp_api import register, AppNode


@register
class EnsureImage4D(AppNode):
    display_name = "Image 4D Tensor"
    description = "Nodes should output images as 4D pytorch Tensors. Some don't. This node ensures that the image has 4 dimensions."
    category = "image/postprocessing"

    inputs = [io.Image.Input("image")]
    outputs = [io.Image.Output("Image")]

    @classmethod
    def execute(cls, image, **kwargs):
        if image.dim() == 4:
            # Nothing to do.
            new_image = image
        elif image.dim() == 2:
            # Just width and height dimensions. Add batch and color dimensions.
            new_image = image.unsqueeze(0)
        elif image.size(dim=2) <= 4:
            # Last dimension contains the colors. Add a batch dimension.
            new_image = image.unsqueeze(0)
        else:
            # Third dimension contains the height. The colors dimension is missing. Re-add it.
            new_image = image.unsqueeze(3)

        return io.NodeOutput(new_image)


@register
class RandomNumber(AppNode):
    display_name = "Random number generator"
    description = "Returns a random number between the min and max inputs. Link with a list to get more than one random number."
    category = "random"

    inputs = [
        io.Float.Input("min", default=0, tooltip="Lowest allowed value."),
        io.Float.Input("max", default=1, tooltip="Highest allowed value."),
        io.AnyType.Input(
            "iterate",
            optional=True,
            tooltip="Connect any list to get a new random number for each item in the list.",
        ),
    ]
    outputs = [
        io.Float.Output("value", display_name="Random float", is_output_list=True),
        io.Int.Output("value_int", display_name="Random int", is_output_list=True),
    ]

    @classmethod
    def execute(cls, **kwargs):
        random_float = random.uniform(kwargs["min"], kwargs["max"])
        return [random_float], [int(round(random_float))]


_LIST_METHODS = {
    "Merge": lambda lists: (itertools.chain(*lists), [None]),
    "Cartesian product": lambda lists: tuple(zip(*itertools.product(*lists))),
    "Filter by last": lambda lists: tuple([itertools.compress(x, lists[-1]) for x in lists[0:-1]]),
    "Shortest": lambda lists: tuple(zip(*zip(*lists))),
    "Expand - First": lambda lists: tuple(
        [x + [x[0]] * (max([len(y) for y in lists]) - len(x)) for x in lists]
    ),
    "Expand - Last": lambda lists: tuple(
        [x + [x[-1]] * (max([len(y) for y in lists]) - len(x)) for x in lists]
    ),
    "Expand - Repeating": lambda lists: tuple(
        zip(*zip(*[x * math.ceil(max([len(y) for y in lists]) / len(x)) for x in lists]))
    ),
}


@register
class CombineLists(AppNode):
    display_name = "Combine lists"
    description = """List utility functions - output slots for which no value exists return [None].

- Merge lists to one list
- Get all combinations (Cartesian product)
- Filter lists by the truthy values in the last list.
- Shorten all lists to the length of the shortest one.
- Expand the lists to the length of the longest one by repeating the first, last or all items in the list.
    """
    io_as_list = True
    category = "utils/list"

    inputs = [
        io.Combo.Input(
            "method",
            options=list(_LIST_METHODS.keys()),
            tooltip="List combination method",
        ),
    ] + [
        io.AnyType.Input(
            f"list_{x + 1}",
            tooltip=f"List input #{x + 1}",
            optional=x >= 2,
        )
        for x in range(0, 5)
    ]
    outputs = [
        io.AnyType.Output(
            f"list_{x + 1}",
            tooltip=f"List output #{x + 1}",
            is_output_list=True,
        )
        for x in range(0, 5)
    ]

    @classmethod
    def execute(cls, **kwargs):
        method = kwargs.pop("method", None)[0]

        if method is None:
            return tuple(*kwargs.values())

        return _LIST_METHODS[method](list(kwargs.values()))
