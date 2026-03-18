import React, {useEffect} from "react";
import {Typography, Accordion, AccordionDetails, AccordionSummary} from "@mui/material";
import ComponentsPanel from "./ComponentsPanel";
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';



const ComponentVisualisation = ({component, chosenComponent, onSetChosenComponent}) => {

    const handleComponentChange = () => {
        onSetChosenComponent(component.name)
    };
    const fontSize = () => {
        switch (true) {
            case component.name.length > 60:
                return '12px';
            case component.name.length > 45:
                return '14px';
            default:
                return 'inherit';
        }
    };

    return (
        <div style={{flex: 1}}>
            <Accordion
                expanded={chosenComponent === component.name}
                onChange={handleComponentChange}
            >
                <AccordionSummary>
                    <Typography style={{ fontSize: fontSize()}}>
                        {component.name}
                    </Typography>
                </AccordionSummary>
                <AccordionDetails>
                    <Typography variant="body2">
                        extension
                    </Typography>
                </AccordionDetails>
            </Accordion>
        </div>
    )
};

{/*
name: str
providedInterface: List[str]
requiredInterface: List[Dict[str, str]]
parameters:
*/}

export default ComponentVisualisation;