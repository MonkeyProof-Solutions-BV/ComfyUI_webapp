import { app } from "../../scripts/app.js";

app.registerExtension(
    {
        name: "api.Selection",
        async nodeCreated(node) {
            mod_node(node)
        },
        async beforeRegisterNodeDef(nodeType, nodeData, app) {
            // This method also works for nodes in sub-graphs.
            if (nodeData.name === "WebApp_Selectioninput") {
                const onNodeCreated = nodeType.prototype.onNodeCreated;

                nodeType.prototype.onNodeCreated = function () {
                    onNodeCreated?.apply(this, arguments);
                    mod_node(this)
                };
            }
        },
    });

function mod_node(node) {
    let optionsInput = node.inputs && node.inputs?.find(w => w.name === "options");
    if (optionsInput?.link === undefined) {
        // Ok. Values are coming from the widget.
    } else {
        console.log("Select options are coming from another node's output. Unable to import these.")
    }

    let selectWidget = node.widgets && node.widgets?.find(w => w.name === "value_in");
    let optionsWidget = node.widgets && node.widgets?.find(w => w.name === "options");
    wireWidgets(optionsWidget, selectWidget);
}


function wireWidgets(optionsWidget, selectWidget) {
    if (!optionsWidget || !selectWidget) {
        console.warn("Missing options or combo widget");
        return;
    }

    optionsWidget.callback = () => {
        refreshOptions(optionsWidget.value, selectWidget);
    };

    setTimeout(() => {
        refreshOptions(optionsWidget.value, selectWidget);
    }, 50);
}

function refreshOptions(optionString, selectWidget) {
    // Split the option string over the newlines and use them as options in the Combo.
    selectWidget.options.values = optionString.split(/\r?\n/);
    selectWidget.options.forceInput = true;
}
