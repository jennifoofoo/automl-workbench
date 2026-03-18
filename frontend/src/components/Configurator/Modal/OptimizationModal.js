import {Box, Button, MenuItem, TextField} from "@mui/material";
import React from "react";

const OptimizationModal = ({optFunParameter, updateOptFuns}) => {
    function removeOptFun(optFun) {
        updateOptFuns(optFunParameter.optimizationFunctions.filter(item => item !== optFun));
    }
    function addOptFun(e){
        updateOptFuns([...optFunParameter.optimizationFunctions, e.target.value]);
    }
    return (
        <Box sx={{ width: "100%", justifyContent: "center", display: "flex" }}>
            <div>
                {optFunParameter.optimizationFunctions.map((optFun) => (
                <div key={optFun}>
                    <TextField
                        size="small"
                        sx={{ input: { color: "white" } }}
                        defaultValue={optFun}
                        InputProps={{
                            readOnly: true,
                        }}
                    />
                    <Button
                        color="error"
                        sx={{ width: "80pt", margin: "8pt" }}
                        variant="outlined"
                        onClick={() => removeOptFun(optFun)}
                    >
                        remove
                    </Button>
                </div>
            ))}
            <TextField
                select
                label="Add optimization function"
                value=""
                onChange={addOptFun}
                variant="outlined"
                sx={{ width: "100%", backgroundColor: '#FFFFFF', marginTop: '6pt' }}
                size="small"
            >
                <MenuItem value="">None</MenuItem>
                {optFunParameter.catDomain.catValues
                    .filter(option => !optFunParameter.optimizationFunctions.includes(option))
                    .map((option) => (
                        <MenuItem key={option} value={option}>
                            {option}
                        </MenuItem>
                    ))}
            </TextField>
            </div>
        </Box>
    );
};
export default OptimizationModal;

