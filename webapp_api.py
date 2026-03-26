"""Web app custom nodes definitions. Available via the api/app category."""

import base64
import itertools
import json
import math
import numpy as np
import sys
import torch

from comfy_api.latest import io
from io import BytesIO
from PIL import Image as PilImage
from PIL import ImageOps
from typing import Callable, Sequence


TT_DICT = {
    "ADV": "Control is only shown when advanced is True.",
    "ORDER": "Control order in its section. Lowest value at the top. Highest at the bottom.",
}


# Module Mappings to ensure the nodes defined here can be used in ComfyUI.
NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}
WEB_DIRECTORY = "./js"


def register(node):
    """Decorator function to register the custom node."""
    node.name = node.get_name()
    NODE_CLASS_MAPPINGS[node.name] = node
    NODE_DISPLAY_NAME_MAPPINGS[node.name] = node.display_name

    node.inputs = [*node.inputs, *node.add_inputs(), *node.default_inputs]
    node.outputs = [*node.outputs, *node.add_outputs(), *node.default_outputs]


@io.comfytype(io_type="PARENT")
class ParentType:
    """Parent Type to add hierarchy to app nodes."""

    Type = str  # Python type hint

    class Input(io.Input):
        def __init__(self, **kwargs):
            super().__init__(
                "parent",
                display_name="Parent",
                tooltip="Web app parent to add the node to.",
                optional=True,
                **kwargs,
            )

    class Output(io.Output):
        def __init__(self, **kwargs):
            super().__init__(display_name="Parent", **kwargs)


@io.comfytype(io_type="Order")
class OrderType:
    """Order Type to add hierarchy to app nodes."""

    Type = str  # Python type hint

    class Input(io.Int.Input):
        def __init__(self, **kwargs):
            super().__init__(
                "order",
                display_name="App order",
                default=10,
                tooltip=TT_DICT["ORDER"],
                optional=True,
                **kwargs,
            )

    class Output(io.Int.Output):
        def __init__(self, **kwargs):
            super().__init__(
                "order+1",
                display_name="Order + 1",
                tooltip="Order number for the next control.",
                **kwargs,
            )


class AppNode(io.ComfyNode):
    """Base web app node."""

    category: str = "api/app"
    display_name: str
    description: str = "App input"
    data_type: io.ComfyTypeIO = None
    io_as_list: bool = False

    @classmethod
    def add_inputs(cls, *args, **kwargs):
        return []

    @classmethod
    def add_outputs(cls, *args, **kwargs):
        return []

    # 3 lists that define the inputs of the node.
    inputs: list = []
    # add_inputs() is inserted here.
    default_inputs = []

    # 3 lists that define the outputs of the node.
    outputs = []
    # add_outputs() is inserted here.
    default_outputs = []

    @classmethod
    def get_name(cls) -> str:
        return "WebApp_" + cls.display_name.replace(" ", "")

    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id=cls.get_name(),
            display_name=cls.display_name,
            category=cls.category,
            inputs=cls.inputs,
            outputs=cls.outputs,
            description=cls.description,
            is_input_list=cls.io_as_list,
        )

    @classmethod
    def validate_inputs(cls, **kwargs) -> bool:
        return cls.custom_validate(**kwargs)

    @classmethod
    def custom_validate(cls, **kwargs) -> bool:
        return True

    @classmethod
    def execute(cls, **kwargs):
        return cls.custom_exec(**kwargs)

    @classmethod
    def custom_exec(cls, **kwargs):
        return None


@register
class Description(AppNode):
    display_name = "Description"
    inputs = [
        ParentType.Input(),
        io.String.Input(
            "description",
            display_name="Description",
            multiline=True,
            tooltip="Web app description.",
        ),
    ]


def _repeat_inp(label: str) -> dict:
    return {
        "id": label.lower(),
        "display_name": label.capitalize(),
        "max": sys.maxsize,
        "tooltip": f"{label.capitalize()} number of child control repeats.",
        "min": 1,
    }


@register
class Grouping(AppNode):
    display_name = "Grouping"
    description = "Web app node for grouping controls."

    inputs = [
        OrderType.Input(),
        io.Boolean.Input("Advanced", default=False, tooltip=TT_DICT["ADV"]),
        io.DynamicCombo.Input(
            "Repeating",
            tooltip="Set the nodes in this grouping to be repeating or not.",
            options=[
                io.DynamicCombo.Option("Just once", inputs=[]),
                io.DynamicCombo.Option(
                    "Repeating",
                    inputs=[
                        io.Int.Input(default=1, **_repeat_inp("Minimum")),
                        io.Int.Input(default=sys.maxsize, **_repeat_inp("Maximum")),
                    ],
                ),
            ],
        ),
    ]
    outputs = [ParentType.Output(), OrderType.Output()]

    @classmethod
    def custom_exec(cls, *args, **kwargs):
        return "JustALink", kwargs.get("order", 0) + 1


class ControlNode(AppNode):
    """Super class for controls.

    Controls that have a value should use ControlNodeValue as superclass."""

    default_inputs = [
        ParentType.Input(),
        OrderType.Input(),
        io.String.Input(
            "tooltip",
            display_name="App tooltip",
            multiline=True,
            optional=True,
            tooltip="Web app control tooltip.",
        ),
    ]
    default_outputs = [OrderType.Output()]

    @classmethod
    def execute(cls, **kwargs):
        outputs = cls.custom_exec(**kwargs)

        if outputs is None:
            outputs = []
        elif isinstance(outputs, io.NodeOutput):
            outputs = [outputs]
        return *outputs, kwargs.get("order", 0) + 1


@register
class Button(ControlNode):
    display_name = "Button"
    description = "Web app Button."


class ControlNodeValue(ControlNode):
    """Super class for controls that do have a value input and output and a default value.

    Outputs a Value and Order. The Value output is the Value_in input. When no Value_in input is drawn, the "Default"
    input is output. When the default value is not available as "Default", override the `get_default` method.
    """

    @classmethod
    def add_inputs(cls) -> list[io.Input]:
        return [
            io.Boolean.Input(
                "advanced",
                display_name="Advanced",
                default=False,
                optional=True,
                tooltip=TT_DICT["ADV"],
            ),
            io.String.Input(
                id="value_from_interface",
                display_name="Value from API interface [as json string]",
                force_input=False,
                optional=True,
                tooltip="To be used when modifying the workflow API json from an external interface. Note that this string is interpreted as a json string. ",
            ),
        ]

    @classmethod
    def get_default(cls, kwargs_dict: dict):
        return kwargs_dict.get("default", None)

    @classmethod
    def add_outputs(cls) -> list[io.Output]:
        return [
            cls.data_type.Output(
                "value", display_name="Value", tooltip="Output value.", is_output_list=True
            )
        ]

    @classmethod
    def execute(cls, **kwargs):
        outputs = cls.custom_exec(**kwargs)

        if outputs is None:
            outputs = []
        elif isinstance(outputs, io.NodeOutput):
            outputs = [outputs]

        app_value = kwargs.get("value_from_interface", "")
        if isinstance(app_value, str) and len(app_value) > 0:
            value_out = json.loads(app_value)
        else:
            value_out = kwargs.get(
                "value_in", kwargs.get("type", {}).get("value_in", cls.get_default(kwargs))
            )

        if isinstance(value_out, str) or not isinstance(value_out, Sequence):
            value_out = [value_out]

        return *outputs, value_out, kwargs.get("order", 0) + 1


class Number(ControlNodeValue):
    """Superclass for numeric input values."""

    data_type: io.ComfyTypeIO
    nr_input_opts = {
        "max": sys.maxsize,
        "min": -sys.maxsize,
        "optional": True,
    }

    @classmethod
    def add_inputs(cls) -> list[io.Input]:
        return super().add_inputs() + [
            cls.data_type.Input(
                id="value_in",
                display_name="Value",
                optional=False,
                tooltip="This value is used when running the workflow in ComfyUI.",
            ),
            cls.data_type.Input(
                "default",
                display_name="App default",
                default=0,
                tooltip="Web app control default value.",
                **cls.nr_input_opts,
            ),
            cls.data_type.Input(
                "minimum",
                display_name="App minimum",
                default=-sys.maxsize,
                tooltip="Web app control minimum value.",
                **cls.nr_input_opts,
            ),
            cls.data_type.Input(
                "maximum",
                display_name="App Maximum",
                default=sys.maxsize,
                tooltip="Web app control maximum value.",
                **cls.nr_input_opts,
            ),
            cls.data_type.Input(
                "step",
                display_name="App step",
                default=1,
                tooltip="Web app control step size.",
                **cls.nr_input_opts,
            ),
        ]


@register
class Float(Number):
    display_name = "Float input"
    description = "Floating point number input"
    data_type = io.Float


@register
class Int(Number):
    display_name = "Integer input"
    description = "Integer number input."
    data_type = io.Int


@register
class EnsureImage4D(AppNode):
    display_name = "Image 4D Tensor"
    description = "Nodes should output images as 4D pytorch Tensors. Some don't. This node ensures that the image has 4 dimensions."
    category = "image/postprocessing"

    inputs = [io.Image.Input("image", display_name="Image")]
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
- Expand the lists to the length of the longest one.
    """
    io_as_list = True
    category = "utils/list"

    inputs = [
        io.Combo.Input(
            "method",
            display_name="Method",
            options=list(_LIST_METHODS.keys()),
            tooltip="List combination method",
        ),
    ] + [
        io.AnyType.Input(
            f"list_{x + 1}",
            display_name=f"List {x + 1}",
            tooltip=f"List input #{x + 1}",
            optional=x >= 2,
        )
        for x in range(0, 5)
    ]
    outputs = [
        io.AnyType.Output(
            f"list_{x + 1}",
            display_name=f"List {x + 1}",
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


def _add_string(multiline: bool) -> io.String.Input:
    return [
        io.String.Input(
            "value_in",
            display_name="Value",
            default="",
            tooltip="Web app control value.",
            optional=False,
            multiline=multiline,
        ),
        io.String.Input(
            "default",
            display_name="Default",
            default="",
            tooltip="Web app control default value.",
            optional=True,
            multiline=multiline,
        ),
    ]


@register
class String(ControlNodeValue):
    display_name = "String input"
    description = "Text input"
    data_type = io.String

    inputs = [
        io.DynamicCombo.Input(
            "type",
            display_name="Mode",
            tooltip="String mode; single or multi line text.",
            options=[
                io.DynamicCombo.Option("Singleline", inputs=_add_string(False)),
                io.DynamicCombo.Option("Multiline", inputs=_add_string(True)),
            ],
        ),
    ]

    @classmethod
    def get_default(cls, kwargs_dict: dict):
        return kwargs_dict["type"]["default"]


@register
class Selection(ControlNodeValue):
    display_name = "Selection input"
    data_type = io.String
    io_as_list = True

    inputs = [
        io.Combo.Input(
            id="value_in",
            options=[],
            display_name="Selection",
            optional=False,
            tooltip="This value is used when running the workflow in ComfyUI.",
        ),
        io.String.Input(
            "options",
            display_name="Options",
            default="",
            multiline=True,
            tooltip="Web app selectable options. New line separated.",
        ),
        io.String.Input(
            "default",
            display_name="Default",
            default="",
            tooltip="Default selected option",
        ),
        io.String.Input(
            "full_options",
            display_name="Full options",
            default="",
            multiline=True,
            tooltip="Full strings hidden behind selectable, shorter strings.",
        ),
        io.Int.Input(
            "maximum",
            display_name="Maximum selection",
            default=1,
            min=1,
            tooltip="Number of items that may be selected at the same time.",
        ),
    ]

    outputs = [
        io.Int.Output(
            "index",
            display_name="Option index",
            tooltip="The indices of the selected values.",
            is_output_list=True,
        ),
        io.String.Output("full_value", tooltip="Full selected value.", is_output_list=True),
    ]

    @classmethod
    def execute(cls, **kwargs):
        # All inputs of the Selection class are lists, as the class's `io_as_list` property is True.

        if len(app_value := kwargs.get("value_from_interface", [""])[0]) > 0:
            sel_items = json.loads(app_value)
        else:
            sel_items = kwargs.get("value_in", cls.get_default(kwargs))

        if isinstance(sel_items, str) or not isinstance(sel_items, Sequence):
            sel_items = [sel_items]

        options = kwargs.get("options", [""])
        if len(options) == 1:
            # Input is one string. Try to split in on newlines.
            options = options[0].split("\n")

        fullOptions = kwargs.get("full_options", [""])
        if len(fullOptions) == 1:
            # Input is one string. Try to split in on newlines.
            fullOptions = fullOptions[0].split("\n")

        sel_index = [options.index(x) if x in options else -1 for x in sel_items]

        if len(options) == len(fullOptions) or max(sel_index) < len(fullOptions):
            fullValue = [fullOptions[x] for x in sel_index]
        else:
            # Cannot select. Return None.
            fullValue = [None]

        # Execute the normal process but remove unneeded outer list levels.
        out_list = super().execute(**{k: v if len(v) > 1 else v[0] for k, v in kwargs.items()})
        return [sel_index], fullValue, *out_list


@register
class Boolean(ControlNodeValue):
    display_name = "Boolean input"
    data_type = io.Boolean

    inputs = [
        io.Boolean.Input(
            id="value_in",
            display_name="Value",
            optional=False,
            tooltip="This value is used when running the workflow in ComfyUI.",
        ),
        io.Boolean.Input(
            "default",
            default=True,
            tooltip="Web app control default value.",
        ),
    ]


@register
class MaskedImage(ControlNode):
    display_name = "Masked Image input"
    description = """Input node for Images and Masks.
    
Base64 encoded representations can be put in as json strings in the "Image_base64" and "Mask_base64" fields of the API json.
This allows for adding multiple images and masks in one go. E.g. "Image_base64": ["IMAGE1_BASE64_STR...", "IMAGE2_BASE64_STR..."],
    """

    inputs = [
        io.Image.Input("image_in", optional=True),
        io.Mask.Input("mask_in", optional=True),
        io.String.Input(
            "image_base64",
            display_name="Image base64 [as json string]",
            tooltip="Base64 encoded images specified as a json (list of) string(s).",
        ),
        io.String.Input(
            "mask_base64",
            display_name="Mask base64 [as json string]",
            tooltip="Base64 encoded masks specified as a json (list of) string(s).",
        ),
    ]
    outputs = [
        io.Image.Output("value_image", display_name="Image", is_output_list=True),
        io.Mask.Output("value_mask", display_name="Mask", is_output_list=True),
    ]

    @classmethod
    def custom_exec(cls, **kwargs):
        if len(kwargs.get("image_base64", "")) > 0:
            image_def = _ensure_list(json.loads(kwargs.get("image_base64")))
            image = [base64_string_to_image(im) for im in image_def]

        elif "image_in" in kwargs:
            image = kwargs["image_in"]
        else:
            # No image inputs, image output should not be used and gets a dummy output.
            image = torch.zeros([1, 64, 64, 1], dtype=torch.float32)

        if len(kwargs.get("mask_base64", [])) > 0:
            image_def = _ensure_list(json.loads(kwargs.get("mask_base64")))
            mask = [base64_string_to_mask(im) for im in image_def]

        elif len(kwargs.get("image_base64", [])) > 0:
            image_def = _ensure_list(json.loads(kwargs.get("image_base64")))
            mask = [base64_imagestring_to_mask(im) for im in image_def]

        elif "mask_in" in kwargs:
            mask = kwargs["mask_in"]
        else:
            mask = torch.zeros(image.shape, dtype=torch.float32)

        return _ensure_list(image), _ensure_list(mask)


def _image_to_tensor(func: Callable[[PilImage], PilImage]) -> Callable[[str], torch.Tensor]:
    """Decorator to convert Pillow images to torch 4D tensors."""

    def inner(base64_data: str) -> torch.Tensor:
        if isinstance(base64_data, Sequence) and not isinstance(base64_data, str):
            return [inner(item) for item in base64_data]

        if len(base64_data) == 0:
            return None
        image_data = base64.b64decode(base64_data)
        image = PilImage.open(BytesIO(image_data))

        conv_image = func(ImageOps.exif_transpose(image))

        if conv_image.mode == "1":
            max_val = 1
        else:
            max_val = 255

        array = np.array(conv_image, np.float32) / max_val
        return torch.from_numpy(array).unsqueeze(0)

    return inner


@_image_to_tensor
def base64_string_to_image(image: PilImage) -> PilImage:
    return image.convert("RGB")


@_image_to_tensor
def base64_string_to_mask(image: PilImage) -> PilImage:
    return image.convert("L")


@_image_to_tensor
def base64_imagestring_to_mask(image: PilImage) -> PilImage:
    if "A" in image.getbands():
        mask_image = ImageOps.invert(image.getchannel("A"))
    else:
        mask_image = PilImage.new("1", image.size, 0)
    return mask_image


def _ensure_list(value) -> list:
    if not isinstance(value, Sequence) or isinstance(value, str):
        return [value]
    return value
