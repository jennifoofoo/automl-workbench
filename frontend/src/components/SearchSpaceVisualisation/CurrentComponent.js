import {Accordion, AccordionDetails, AccordionSummary, Typography} from "@mui/material";
import React, {useState} from "react";
import ComponentVisualisation from "./ComponentVisualisation";


const CurrentComponent = ({currentComponentName, visualisation}) => {
    const [open, setOpen] = useState(false);

    const chosenComponent = () => {
        return visualisation.components.find((component) => component.name === currentComponentName);
    };

    const fontSize = () => {
        switch (true) {
            case chosenComponent().name.length > 60:
                return '12px';
            case chosenComponent().name.length > 45:
                return '14px';
            default:
                return 'inherit';
        }
    };


    return chosenComponent() && (<Accordion
        expanded={open}
        onChange={() => setOpen(!open)}
        >
        <AccordionSummary>
            <Typography style={{ fontSize: fontSize()}}>
                {chosenComponent().name}
            </Typography>
        </AccordionSummary>
        <AccordionDetails>
            <Typography variant="body2">
                extension
            </Typography>
        </AccordionDetails>
    </Accordion>);
}

export default CurrentComponent;


