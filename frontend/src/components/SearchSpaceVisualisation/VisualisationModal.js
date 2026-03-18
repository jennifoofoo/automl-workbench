import React, { useEffect, useState, useRef } from "react";

import {
    Box,
    Button,
    Checkbox,
    FormControlLabel, FormGroup,
    Input,
    MenuItem,
    Modal,
    Slider,
    TextField,
    Typography
} from "@mui/material";
import SearchSpaceGraph from "./SearchSpaceGraph";
import ComponentsPanel from "./ComponentsPanel";
import GraphPreparer from "./GraphPreparer";
import ComponentVisualisation from "./ComponentVisualisation";
import CurrentComponent from "./CurrentComponent";

  const style = {
    position: "absolute",
    top: "50%",
    left: "50%",
    transform: "translate(-50%, -50%)",
    width: "80%",
    height: "90%",
    backgroundColor: "RGB(242, 242, 242)",
    boxShadow: 24,
    p: 4,
    border: "2px solid #000",
    borderRadius: "8pt",
    overflowX: "auto",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    overflowY: "hidden",
  };






const VisualisationModal = (props) => {
    const [chosenNode, setChosenNode] = useState({})
    const handleClose = () => {
        props.onSetOpen(false)
    };



    if(!(props.open&&props.visualisation)) return;
      return (
        <Modal open={props.open} onClose={handleClose}>
            <Box sx={style}>
                <div style={{flex: 1, display: "flex", flexDirection: "row", height: "100%"}}>
                    <div style={{flex: "3 0 0", display: "flex", flexDirection: "column"}}>
                        <Typography variant="h5">Searchspace</Typography>
                        <Typography variant="body1">current label: {props.visualisation.label}</Typography>
                        <div style={{flex: 1, border: "1px solid #ccc", height: "90%"}}>
                            <GraphPreparer
                                divId="SearchSpaceNetwork"
                                visualisation={props.visualisation}
                                selectedNode={chosenNode}
                                onNodeSelected={setChosenNode}
                                mostRecentRun={props.mostRecentRun}
                            />
                        </div>
                    </div>
                    <div style={{flex: 1, display: "flex", flexDirection: "column", marginLeft: 10, overflowY:"scroll"}}>

                            {props.visualisation &&
                                (<CurrentComponent
                                    currentComponentName={chosenNode}
                                    visualisation={props.visualisation} />)}
                            <ComponentsPanel
                                visualisation={props.visualisation}
                                chosenComponent={chosenNode}
                                onSetChosenComponent={setChosenNode}
                            />
                    </div>
                </div>
            </Box>
        </Modal>
  );
};

export default VisualisationModal;






