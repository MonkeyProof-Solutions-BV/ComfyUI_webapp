# ComfyUI_webapp

ComfyUI custom nodes library to define a web app interface in your ComfyUI workflows.

These nodes are meant to define a simple web app in a simple way. If you want precise control over the resulting app, you may want to define it in a different way.

    web app      = workflow app definition + app framework look and feel config + app framework
    workflow run = workflow definition     + values selected in the web app.

## Recommended Workflow organization

- sub-graph node - for running the workflow from the ComfyUI server
  - web app sub-graph node
    - add web app control nodes and web app specific meta-data.
  - First step sub-graph
    - nodes for performing step 1 in the workflow
  - ...
  - Last step sub-graph

## Problem + solution

So you've created the perfect Gen. AI workflow and need to make it available to others that cannot handle more than a few controls?

## Goals

- use what you already know

    when you can create ComfyUI workflows, you can add extra nodes that define what should be settable by a user from an app.

- define in one location

    Users will be familiar with their workflow as its shown in the graph. Any other view requires having to make a mental mapping of nodes and app inputs.

- No frontend lock-in.

    a generic definition allows for switching between frontend frameworks later.

- limit the frontend details

    The web app definition in Comfy should focus on what should be available, not how. Whether numeric inputs are shown as edit fields or sliders should be a frontend framework look and feel configuration, not a recurring setting in your Comfy workflow.

- One workflow export

  - Nodes are available in the Workflow API export, so only one file needs to be exported to create and run the app.

- Ease using lists

    ComfyUI nodes will perform their task on all items in a list.

## Organizing the app

When you have more than a couple of inputs to add to your app, you may want to add some structure.

### Grouping

Controls can be organized by connection the `Parent` output and input slots or just added to the app.

Multiple nodes connected to a `Repeats` node means that they should have the same number of items. In the app this may be implemented as a table. The workflow is probably going to loop over these lists together.

`Grouping` nodes group their input nodes. Depending on the look and feel config this could be tabs, columns, (collapsible) sections, etc. Nested `Grouping` nodes could mean different things depending on their level.

### Node Order

The order of controls and sections can be controlled with their order numbers. The lower the number, the higher in the app.
When controls or sections have the same order, they are sorted alphabetically by their title, and ultimately by their identifier.
