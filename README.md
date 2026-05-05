# ComfyUI_webapp

This ComfyUI custom nodes library lets you define a web app interface in your ComfyUI workflows. The definition must be converted by a web app framework to the actual web app.

These nodes are meant to define a simple web app in a simple way. Add extra nodes for workflow inputs the end user must set, add extra information to guide the user, and connect to the corresponding workflow nodes.

    web app      = workflow API export + web app framework + look and feel config
    workflow run = workflow API export + values selected in the web app.

If you want more control over the resulting app, you may want to build the app directly from your web app framework of choice.

For an example of a ComfyUI WebApp API integration, please refer to the [Simian WebApps](https://github.com/Simian-Web-Apps/Simian-ComfyUI-WebApps) integration.

## Recommended Workflow organization

To reduce the visual clutter that extra nodes bring, we recommend putting the WebApp API nodes in a sub-graph*. You can connect the outputs of the nodes with the output slots of the sub-graph and connect it with your workflow. The input widgets of the nodes can be connected to the inputs of the sub-graph, allowing the workflow to be run from the ComfyUI server as before.

Note that when you sub-graph your full workflow, you get a one node interface with the connected input widgets from the Web App API nodes.

\* Note that sub-graphs are unpacked in workflow API exports.

## Goals

- use what you already know

    when you can create ComfyUI workflows, you can add extra nodes that define what should be settable by a user from an app.

- define in one location

    Users will be familiar with their workflow as its shown in the graph. Any other view requires having to make a mental mapping of nodes and app inputs.

- No frontend lock-in.

    a generic definition allows for switching to another web app framework.

- limit the frontend details

    The web app definition in Comfy should focus on what should be available, not how. Whether numeric inputs are shown as edit fields or sliders should be a frontend framework look and feel configuration, not a recurring setting in your Comfy workflow.

- One workflow export

  - Nodes are available in the Workflow API export, so only one file needs to be exported to define and run the app.

- Ease using lists

    ComfyUI nodes will perform their task on all items in a list. All WebApp API nodes' workflow outputs are lists.

## Organizing the app

When you have more than a couple of inputs to add to your app, you may want to add some structure.

### Grouping

Nodes can be organized by connection the `Parent` input slot to a Grouping node. Otherwise, they are just added to the root of the app.

Setting a Grouping node's mode to `Repeating` and connecting other nodes means that they should have the same number of items. In the app this may be implemented as a table. The workflow is probably going to loop over these lists together.

`Grouping` nodes group the connected nodes. Depending on the selected mode, this could be tabs, columns, and (collapsible) sections.
### Node Order

The order of controls and sections can be controlled with their order numbers. The lower the number, the higher in the app.
When controls or sections have the same order, they are sorted alphabetically by their title, (and when that is not enough by their workflow `id`).

## Features

Adds custom ComfyUI nodes:

- WebApp API nodes that can be added to workflows from webapp_api.py:
  - Numeric, text, boolean, selection, image and mask input nodes.
  - Nodes allow for guiding the user by restricting the allowed values, adding tooltips and descriptions, grouping inputs.
  - The nodes allow for connecting inputs that are passed through as output when the workflow is run from the server.
  - When run from an app, values are put in the workflow prompt as a string representation of a json list with the values to use in the workflow. For instance, two image widths would be sent as "[800, 1024]". The WebApp node unpacks them to a list of integers and the workflow loops over the values.

- Helper nodes from extra_nodes.py:
  - EnsureImage4D: Image inputs that are missing a dimension are output as 4D Pytorch tensors.
  - RandomNumber: Creates a random float and int number between the minimum and maximum inputs. When any of the inputs is a list, the node creates a random number for all items in the list.
  - CombineLists: Accepts multiple lists as input, and outputs one or more lists based on the selected method.

A helper function 'process_workflow_api' in interpret_json.py that:

- Reads the WebApp API nodes from the workflow API file
- Creates a dict with node groups identifiers as keys, and lists of the child node definitions, to ease building a web app. Nodes without a parent are put in the 'root' list.
- Sorts the lists of child nodes based on their 'order', 'title', and 'id'.

## Example

- basic_webapp_api_example.py:
  - Contains the DemoImageInputNodes.json workflow API where a masked image is pasted onto a background image.
  - The script runs the workflow on localhost by base64 encoding three images and one mask (not included!). Two background images are combined in one json list of strings, ensuring that the masked image is pasted onto both backgrounds.
  - To run it:
    - add two background images, and name them "ComfyUI_back1.png" and "ComfyUI_back2.png",
    - an image named "ComfyUI_image.png",
    - and a mask named "ComfyUI_mask.png"
    - Start your local ComfyUI server and run the script.
