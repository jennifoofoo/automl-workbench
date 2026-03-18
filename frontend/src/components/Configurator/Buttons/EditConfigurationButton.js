import React, { useEffect, useState } from "react";
import { IconButton, Tooltip } from "@mui/material";
import { Settings } from "@mui/icons-material";
import axios from "axios";
import ConfigurationModal from "../Modal/ConfigurationModal";
import {toast} from "react-toastify";

const EditConfigurationButton = (props) => {
  const [componentConfiguration, setComponentConfiguration] = useState();
  const [open, setOpen] = useState(false);
  const [changedParameter, setChangedParameter] = useState();
  const [enabled, setEnabled] = useState(false);

  useEffect(() => {
    setEnabled(props.hasOwnProperty("port") && props.port !== 0)
  }, [props]);
  //fetches the API and opens the modal with json content
  const getConfiguration = async () => {
    try {
      let _port = props.port;
      let url = "http://localhost:" + process.env.REACT_APP_FCP +"/set-" + props.type;
      await axios.post(url, { _port });
      const getResponse = await axios.get(
        "http://localhost:"+ process.env.REACT_APP_FCP +"/get-" + props.type + "-config"
      );
      setComponentConfiguration(getResponse.data);
      setOpen(true);
    } catch (postError) {
      toast.error("There was a problem while setting the component or fetching the configuration of "+props.type+", check console for information");
      console.error(postError);
    }
  };

  //interaction with the component (updating one parameter and integrating the answer)
  const updateConfig = (updatedParameter) => {
    setChangedParameter(updatedParameter);
    sendChangedParameter(updatedParameter);
    console.log(updatedParameter);
  }
  const sendChangedParameter = async (configurableParameter) => {
    const url = "http://localhost:"+ process.env.REACT_APP_FCP +"/set-"+props.type+"-config";
    try {
      const response = await axios.post(url, {configurableParameter});
      console.log(response);
      if(response.data.hasOwnProperty("errorDescription")) toast.error(response.data.errorDescription);
      setComponentConfiguration(response.data.updatedConfigOptions);
    } catch (error) {
      toast.error("There was a problem while changing the configuration of "+props.type+", check console for information");
      console.error(error);
    }
  };

  const setComponentIsSet = (isSet) =>{
    if(isSet){
        props.onSetComponent((prevState) => ({
                  ...prevState,
                  config: componentConfiguration
                }));
    }
    props.onSetComponentIsSet(isSet);
  };

  //resets the component to original state
  const handleReset = async () => {
    const url = "http://localhost:"+ process.env.REACT_APP_FCP +"/reset-"+props.type+"-config";
    try {
      const response = await axios.get(url, {}); //was with {}
      console.log(response);
      setComponentConfiguration(response.data);
    } catch (error) {
      toast.error("There was a problem while resetting the configuration of "+props.type+", check console for information");
      console.error(error);
    }
  };

  const fileUpload = async (fileName, fileData) => {
    const url = "http://localhost:"+ process.env.REACT_APP_FCP +"/upload-data-set";
    const chunks = splitFileIntoChunks(fileData)
    const name = fileName
    try {
      await axios.post(url, {name})
      for (let i = 0; i < chunks.length; i++) {
        const chunk = chunks[i]
        await axios.post(url, {chunk})
      }
      const answer = await axios.post(url, {})
      setComponentConfiguration(answer.data.updatedConfigOptions);
    } catch (error) {
      toast.error("There was a problem with the file upload, check console for information");
      console.error(error);
    }
  };

  const splitFileIntoChunks = (file) => {
    let chunks = [];
    let offset = 0;
    const chunkSize = 64 * 1024
    while(offset < file.length) {
         const chunk = file.slice(offset, offset + chunkSize);
         chunks.push(chunk);
         offset += chunkSize;
    }
    return chunks;
  }


  return (
    <>
      {/*<Button onClick={() => console.log(componentConfiguration)}>Log</Button>*/}
      <Tooltip title="Configure" placement="right" arrow>
        <IconButton
            onClick={getConfiguration}
            sx={{ marginTop: "6pt" }}
            disabled={!enabled}
            >
          <Settings />
        </IconButton>
      </Tooltip>
      <ConfigurationModal
        modalContent={componentConfiguration}
        open={open}
        onSetOpen={setOpen}
        name={props.name}
        onSetComponentIsSet={setComponentIsSet}
        onSetNewParameter={updateConfig}
        onFileUpload={fileUpload}
        onReset={handleReset}
      />
    </>
  );
};

export default EditConfigurationButton;
