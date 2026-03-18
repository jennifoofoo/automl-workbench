import React, {useEffect, useState} from "react";
import ComponentVisualisation from "./ComponentVisualisation";
import {Typography} from "@mui/material";

const ComponentsPanel = ({visualisation, chosenComponent, onSetChosenComponent}) => {
    return (
        <div style={{
            display: "flex",
            flexFlow: "column",
            border: "1px solid #ccc",
            height: "100%",
            width: "100%",
            overflowY: "scroll",
            justifyContent: "space-around",
        }}>
            {visualisation.components.map((component) => {
                return(
                    <ComponentVisualisation
                        key={component.name}
                        component={component}
                        chosenComponent={chosenComponent}
                        onSetChosenComponent={onSetChosenComponent}
                    />
                )})}
        </div>
    )
};

export default ComponentsPanel;