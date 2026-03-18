import React, { useEffect, useState } from "react";
import { Box, MenuItem, TextField } from "@mui/material";
import axios from "axios";

const SelectComponentButton = ({ label, type, component, onSetComponent }) => {
  const [availableComponents, setAvailableComponents] = useState({});

  useEffect(() => {
    getConfiguration();
  }, [component]);

  const setApiUrl = () => {
    return "http://localhost:"+process.env.REACT_APP_FCP+"/get-available-" + type;
  };

  //fetches the API and opens the modal with json content
  const getConfiguration = () => {
    let url = setApiUrl();
    try {
      axios.get(url).then((jsonResponse) => {
        setAvailableComponents(jsonResponse.data);
      });
    } catch (error) {
      console.error(error);
    }
  };

  const handleChange = (event) => {
    console.log(availableComponents);
    let _port = 0;
    Object.values(availableComponents).map((components, index) => {
      components.map((component) => {
        if (component.componentName === event.target.value) {
          _port = component.port;
        }
      });
    });

    onSetComponent((prevState) => ({
      ...prevState,
      name: event.target.value,
      port: _port,
    }));
  };

  if (typeof component.name !== "string") {
    return <div>Loading...</div>;
  }

  return (
      <TextField
        select
        label={"Choose " + label}
        value={component.name}
        onChange={handleChange}
        variant={"outlined"}
        sx={{ width: "100%", backgroundColor: '#FFFFFF', marginTop:'6pt'}}
        // color={"warning"}
        // background={'#FFFFFF'}

        size="small"
        onClick={getConfiguration}
        // fullWidth
      >
        <MenuItem value="">None</MenuItem>
        {Object.values(availableComponents).map((_componentsList) => {
          return _componentsList.map((component, index) => {
            return (
              <MenuItem key={index} value={component.componentName}>
                {component.componentName}
              </MenuItem>
            );
          });
        })}
        {/*{Object.values(availableComponents).map((key) => {*/}
        {/*  console.log(key);*/}
        {/*  return availableComponents[key].map((name) => (*/}
        {/*    <MenuItem value={name}>{name}</MenuItem>*/}
        {/*  ));*/}
        {/*})}*/}
      </TextField>
  );
};

export default SelectComponentButton;
