"""Web app custom nodes definitions. Available via the api/app category."""

import base64
import json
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
                "Parent",
                tooltip="Web app parent to add the node to.",
                optional=True,
                **kwargs,
            )

    class Output(io.Output):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)


class AppNode(io.ComfyNode):
    """Base web app node."""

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

    @classmethod
    def get_name(cls) -> str:
        return "WebApp_" + cls.display_name.replace(" ", "")

    default_inputs = []
    default_outputs = []
    inputs: list = []
    outputs = []

    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id=cls.get_name(),
            display_name=cls.display_name,
            category="api/app",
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
        io.String.Input("Description", multiline=True, tooltip="Web app description."),
    ]


@register
class Grouping(AppNode):
    display_name = "Grouping"
    description = "Web app node for grouping controls."

    inputs = [
        io.Int.Input("Order", display_name="App order", default=10, tooltip=TT_DICT["ORDER"]),
        io.Boolean.Input("Advanced", default=False, tooltip=TT_DICT["ADV"]),
    ]
    outputs = [ParentType.Output(), io.Int.Output("Order+1")]

    @classmethod
    def custom_exec(cls, *args, **kwargs):
        return "JustALink", kwargs.get("Order", 0) + 1


@register
class Repeats(AppNode):
    display_name = "Repeat nodes"
    nr_input_opts = {
        "max": sys.maxsize,
        "min": 1,
    }

    inputs = [
        ParentType.Input(),
        io.Int.Input(
            "Minimum",
            default=1,
            tooltip="Web app control minimum value.",
            **nr_input_opts,
        ),
        io.Int.Input(
            "Maximum",
            default=sys.maxsize,
            tooltip="Web app control maximum value.",
            **nr_input_opts,
        ),
    ]

    outputs = [ParentType.Output()]


class ControlNode(AppNode):
    """Super class for controls.

    Controls that have one value should use ControlNodeValue as superclass."""

    default_inputs = [
        ParentType.Input(),
        # io.String.Input(
        #     "Parent",
        #     tooltip="Web app section to add the control to.",
        #     optional=True,
        #     force_input=True,
        # ),
        io.Int.Input(
            "Order", display_name="App order", default=10, optional=True, tooltip=TT_DICT["ORDER"]
        ),
        io.String.Input(
            "Tooltip",
            display_name="App tooltip",
            multiline=True,
            optional=True,
            tooltip="Web app control tooltip.",
        ),
    ]
    default_outputs = [
        io.Int.Output(
            "Order+1", display_name="Order + 1", tooltip="Order number for the next control."
        )
    ]

    @classmethod
    def execute(cls, **kwargs):
        outputs = cls.custom_exec(**kwargs)

        if outputs is None:
            outputs = []
        elif isinstance(outputs, io.NodeOutput):
            outputs = [outputs]
        return *outputs, kwargs.get("Order", 0) + 1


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
            io.Boolean.Input("Advanced", default=False, optional=True, tooltip=TT_DICT["ADV"]),
            io.String.Input(
                id="value_from_interface",
                display_name="Value from interface [as json string]",
                force_input=False,
                optional=True,
                tooltip="Fill only when putting a (list of) value(s) in this node from your app.",
            ),
        ]

    @classmethod
    def get_default(cls, kwargs_dict: dict):
        return kwargs_dict.get("Default", None)

    @classmethod
    def add_outputs(cls) -> list[io.Output]:
        return [
            cls.data_type.Output(
                "Value", display_name="Value", tooltip="Output value.", is_output_list=True
            )
        ]

    @classmethod
    def execute(cls, **kwargs):
        outputs = cls.custom_exec(**kwargs)
        print(cls.__dict__)
        print(kwargs)

        if outputs is None:
            outputs = []
        elif isinstance(outputs, io.NodeOutput):
            outputs = [outputs]

        app_value = kwargs.get("value_from_interface", "")
        if isinstance(app_value, str) and len(app_value) > 0:
            value_out = json.loads(app_value)
        else:
            value_out = kwargs.get(
                "Value_in", kwargs.get("Type", {}).get("Value_in", cls.get_default(kwargs))
            )

        if isinstance(value_out, str) or not isinstance(value_out, Sequence):
            value_out = [value_out]

        return *outputs, value_out, kwargs.get("Order", 0) + 1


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
                id="Value_in",
                optional=False,
                display_name="Value",
                tooltip="This value is used when running the workflow in ComfyUI.",
            ),
            cls.data_type.Input(
                "Default",
                display_name="App default",
                default=0,
                tooltip="Web app control default value.",
                **cls.nr_input_opts,
            ),
            cls.data_type.Input(
                "App minimum",
                default=-sys.maxsize,
                tooltip="Web app control minimum value.",
                **cls.nr_input_opts,
            ),
            cls.data_type.Input(
                "App maximum",
                default=sys.maxsize,
                tooltip="Web app control maximum value.",
                **cls.nr_input_opts,
            ),
            cls.data_type.Input(
                "App step",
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


def _add_string(multiline: bool) -> io.String.Input:
    return [
        io.String.Input(
            "Value_in",
            display_name="Value",
            default="",
            tooltip="Web app control value.",
            optional=False,
            multiline=multiline,
        ),
        io.String.Input(
            "Default",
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
            "Type",
            tooltip="String type; single or multi line text.",
            options=[
                io.DynamicCombo.Option("Singleline", inputs=_add_string(False)),
                io.DynamicCombo.Option("Multiline", inputs=_add_string(True)),
            ],
        ),
    ]

    @classmethod
    def get_default(cls, kwargs_dict: dict):
        return kwargs_dict["Type"]["Default"]


@register
class Selection(ControlNodeValue):
    display_name = "Selection input"
    data_type = io.String
    io_as_list = True

    inputs = [
        io.Combo.Input(
            id="Value_in",
            options=[],
            display_name="Value",
            optional=False,
            tooltip="This value is used when running the workflow in ComfyUI.",
        ),
        io.String.Input(
            "Options",
            default="",
            multiline=True,
            tooltip="Web app selectable options. New line separated.",
        ),
        io.String.Input(
            "Default",
            default="",
            tooltip="Default selected option",
        ),
        io.Int.Input(
            "Maximum selection",
            default=1,
            min=1,
            tooltip="Number of items that may be selected at the same time.",
        ),
    ]

    outputs = [
        io.Int.Output(
            "Index",
            display_name="Option index",
            tooltip="The indices of the selected values.",
            is_output_list=True,
        )
    ]

    @classmethod
    def execute(cls, **kwargs):
        # All inputs of the Selection class are lists, as the class's `io_as_list` property is True.

        print(kwargs)
        if len(app_value := kwargs.get("value_from_interface", [""])[0]) > 0:
            sel_items = json.loads(app_value)
        else:
            sel_items = kwargs.get("Value_in", cls.get_default(kwargs))

        if isinstance(sel_items, str) or not isinstance(sel_items, Sequence):
            sel_items = [sel_items]

        options = kwargs.get("Options", [""])
        if len(options) == 1:
            # Input is one string. Try to split in on newlines.
            options = options[0].split("\n")

        sel_index = [options.index(x) if x in options else -1 for x in sel_items]

        # Execute the normal process but remove unneeded outer list levels.
        out_list = super().execute(**{k: v if len(v) > 1 else v[0] for k, v in kwargs.items()})
        return [sel_index], *out_list


@register
class Boolean(ControlNodeValue):
    display_name = "Boolean input"
    data_type = io.Boolean

    inputs = [
        io.Boolean.Input(
            id="Value_in",
            display_name="Value",
            optional=False,
            tooltip="This value is used when running the workflow in ComfyUI.",
        ),
        io.Boolean.Input(
            "Default",
            default=True,
            tooltip="Web app control default value.",
        ),
    ]


@register
class MaskedImage(ControlNode):
    display_name = "Masked Image input"

    inputs = [
        io.Image.Input("Image_in", optional=True),
        io.Mask.Input("Mask_in", optional=True),
        io.String.Input("Image_base64", tooltip="Base64 encoded image."),
        io.String.Input("Mask_base64", tooltip="Base64 encoded mask."),
    ]
    outputs = [io.Image.Output("Value"), io.Mask.Output("Value_Mask", display_name="Mask")]

    @classmethod
    def custom_exec(cls, **kwargs):
        if len(kwargs.get("Image_base64", [])) > 0:
            image = base64_string_to_image(kwargs.get("Image_base64"))
        elif "Image_in" in kwargs:
            image = kwargs["Image_in"]
        else:
            # No image inputs, image output should not be used and gets a dummy output.
            image = torch.zeros([1, 64, 64], dtype=torch.float32)

        if len(kwargs.get("Mask_base64", [])) > 0:
            mask = base64_string_to_mask(kwargs["Mask_base64"])
        elif len(kwargs.get("Image_base64", [])) > 0:
            mask = base64_imagestring_to_mask(kwargs["Image_base64"])
        elif "Mask_in" in kwargs:
            mask = kwargs["Mask_in"]
        else:
            mask = torch.zeros(image.shape, dtype=torch.float32)

        return image, mask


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
