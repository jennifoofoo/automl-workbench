import React, { useEffect, useState } from "react";
import { MenuItem, TextField } from "@mui/material";
import axios from "axios";

const SelectLabelButton = ({
  onSetLabel,
  label,
  // evaluator,
  // optimizer,
  // controller,
  allowSetLabel,
}) => {
  const [availableLabels, setAvailableLabels] = useState([]);

  useEffect(() => {
    getConfiguration();
  }, [allowSetLabel]);

  // fetches the API and opens the modal with json content
  const getConfiguration = () => {
    let url = "http://localhost:"+ process.env.REACT_APP_FCP +"/get-available-labels";
    try {
      axios.get(url).then((jsonResponse) => {
        setAvailableLabels(jsonResponse.data);
      });
    } catch (error) {
      console.error(error);
    }
  };

  const handleChange = (event) => {
    onSetLabel(event.target.value);
  };

  if (!availableLabels) {
    return <div>Loading...</div>;
  }

  return (
    <TextField
      onClick={getConfiguration}
      disabled={!allowSetLabel}
      select
      label={"Choose Label"}
      value={label}
      onChange={handleChange}
      sx={{
        width: "100%",
        height: "auto",
        backgroundColor: "white",
        marginTop: "6pt",
      }}
      size="small"
      variant="outlined"
      // fullWidth
    >
      <MenuItem value="">None</MenuItem>
      {Object.values(availableLabels).map((value, index) => {
        return (
          <MenuItem key={value + index} value={value}>
            {value}
          </MenuItem>
        );
      })}
    </TextField>
  );
};

export default SelectLabelButton;
