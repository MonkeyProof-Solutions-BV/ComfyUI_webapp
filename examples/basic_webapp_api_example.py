"""Webapp API example where a masked image is overlain over two background images in combination with
two X-coordinates, creating four images.

The workflow API .json file contains extra information with which a GUI can be filled for the workflow.
This example does not use websockets, but those can also be used to run this workflow API.

Note that no images are included in the example, and that the background images should be the same size, as they are
put in one batch.

- ComfyUI_image.png: object to put in the backgrounds.
- ComfyUI_mask.png: mask of the object image.
- ComfyUI_back1.png: background image one.
- ComfyUI_back2.png: background image two.
"""

import os
import json
from urllib import request
import base64


def queue_prompt(prompt):
    p = {"prompt": prompt}

    data = json.dumps(p).encode("utf-8")
    req = request.Request("http://127.0.0.1:8188/prompt", data=data)
    request.urlopen(req)


# Load the test workflow.
folder = os.path.dirname(__file__)
with open(rf"{folder}\DemoImageInputNodes.json") as f:
    prompt = json.load(f)


# Put the image to put over the background in the prompt.
with open(rf"{folder}\ComfyUI_image.png", "rb") as f:
    prompt["1"]["inputs"]["image_base64"] = '"' + base64.b64encode(f.read()).decode("utf-8") + '"'

# Set the mask to select contents from the image.
with open(rf"{folder}\ComfyUI_mask.png", "rb") as f:
    prompt["1"]["inputs"]["mask_base64"] = '"' + base64.b64encode(f.read()).decode("utf-8") + '"'


# Put two background images in as a json list with two base64 strings.
# (Note that they should have the same size, as they will be put in one batch in the workflow.)
back_images = []
for file in ["ComfyUI_back1.png", "ComfyUI_back2.png"]:
    with open(rf"{folder}\{file}", "rb") as f:
        back_images.append(base64.b64encode(f.read()).decode("utf-8"))

prompt["3"]["inputs"]["image_base64"] = json.dumps(back_images)

# Put Two X values and one Y value in the "value_from_interface" field of their nodes.
prompt["6"]["inputs"]["value_from_interface"] = "[200, 300]"  # This is a list of Ints :)
prompt["7"]["inputs"]["value_from_interface"] = "200"


# Run the prompt
queue_prompt(prompt)
