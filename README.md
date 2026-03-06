# ComfyUI_webapp

ComfyUI custom nodes library to define a web app interface in your ComfyUI workflows.

## Goals

- keep the learning curve flat;

    when you can create ComfyUI workflows, you can add and connect some extra nodes.

- reduce complexity

    Users will be familiar with their workflow as its shown in the graph. Any other view requires having to make a mental mapping of nodes and app inputs.

- No frontend lock-in.

    a generic definition allows for switching between frontend frameworks later.

- reduce injection of frontend details

    The web app definition in Comfy should focus on what should be available, not how.  whether numeric inputs are shown as edit fields or sliders should be a frontend framework configuration - not a recurring setting in Comfy.

- Why use nodes?

  - To help your app's users extra information should be added: extra descriptions; restrictions on inputs
  - Nodes are available in the Workflow API export

Controls can be organized with Sections or just added to the app.
The order of controls and sections can be controlled with their order numbers. The lower the number, the higher in the app.
When controls or sections have the same order, they are sorted alphabetically by their Label.
Negative order numbers should be used sparingly. The default order is 10.
