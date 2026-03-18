import React, { useEffect, useState, useRef } from "react";
import {
    Box,
    Button,
    Checkbox,
    FormControlLabel, FormGroup,
    MenuItem,
    Modal,
    Slider,
    TextField,
    Typography
} from "@mui/material";
import Select, { SelectChangeEvent } from '@mui/material/Select';
import {toast} from "react-toastify";



const ConfigurationModal = (props) => {
  const [configData, setConfigData] = useState();
  const [parameterValues, setParameterValues] = useState([]);
  const [interactionPossible, setInteractionPossible] = useState(true);
  const [delay, setDelay] = useState(-1);
  const textFieldInput = useRef('');

  //ensures that API-data is loaded before the modal opens
  useEffect(() => {
      if(props.modalContent){
      setParameterValues(props.modalContent.parameters.map((configGroup) => {
          if (configGroup.hasOwnProperty("nonSetParameter")) {
              if(configGroup.paramType === 'SUBSET') {
                  return configGroup.catDomain.catValues.map((name) => false);
              }
              else return "";
          } else if (configGroup.hasOwnProperty("paramType")) {
              switch (configGroup.paramType) {
                  case `INTEGER`:
                      return configGroup.hasOwnProperty("intValue") ? configGroup.intValue : "";
                  case `DOUBLE`:
                      //rounding problem from backend to frontend, it's the rounded value in the backend as well.
                      return configGroup.hasOwnProperty("doubleVal") ? configGroup.doubleVal.toFixed(2) : "";
                  case `SUBSET`:
                      if(configGroup.hasOwnProperty("subSet")){
                          return configGroup.catDomain.catValues.map((name) => {
                              return (configGroup.subSet.element.indexOf(name) !== -1)
                          })
                      } else return configGroup.catDomain.catValues.map((name) => false)
                  case `CATEGORICAL`:
                      return configGroup.hasOwnProperty("stringval") ? configGroup.stringval : "";
                  case `UPLOAD`:
                      return configGroup.hasOwnProperty("stringval") ? configGroup.stringval : "";
                  case 'STRING':
                      return configGroup.hasOwnProperty("stringval") ? configGroup.stringval : "";
                  default:
                      return [];
              }
          } else return "";
      }))
        setConfigData(props.modalContent);
        setInteractionPossible(true);
      }}, [props.modalContent]);

  useEffect(() => {
    if(delay !== -1){
        textFieldInput.current = parameterValues[delay];
    }
  }, [parameterValues]);

  useEffect(() => {
    if(delay!== -1){
        const timeOutId = setTimeout(() => sendNumericalTextfieldInput(textFieldInput.current), 1000);
        return () => clearTimeout(timeOutId);
    }
  }, [delay]);


  const handleClose = () => {
    props.onSetOpen(false);
  };

  const sendNewParameter = (configurableParameter) => {
    setInteractionPossible(false);
    props.onSetNewParameter(configurableParameter)
  }
  const changeParameterValue = (index, value) => {
      setParameterValues((prevParameterValues) => {
          const newParameterValues = [...prevParameterValues];
          newParameterValues[index] = value;
          return newParameterValues;
      });
  };

    //checks if everything is set, warns the user if it is not
    const saveConfigData = () => {
        let missingValue = "";
        for (let index = 0; index < configData.parameters.length; index++) {
              let configurableParameter = configData.parameters[index];
              let parameterValue = parameterValues[index];
              if(configurableParameter.hasOwnProperty("nonSetParameter")){
                if(parameterValues[index] === "" ||
                    (configurableParameter.paramType === 'SUBSET' &&
                    parameterValue.indexOf(true) === -1))
                    {
                    missingValue = configurableParameter.name;
                    }
                break;
            }
        }
        if(missingValue !== "") {
            props.onSetComponentIsSet(false);
            toast.warn(`You have not set every parameter, ${missingValue} needs to be set before the run`,
                {
                    position: "top-left",
                    autoClose: 5000,
                    hideProgressBar: true,
                    pauseOnHover:true,
                    theme:"light"});
        } else {
            props.onSetComponentIsSet(true);
        }
        props.onSetOpen(false);
    };

  const sendNumericalParameter = (newValue, parameterIndex) => {
      let configurableParameter = {...configData.parameters[parameterIndex]};
      if(configurableParameter.paramType === `INTEGER`) {
          configurableParameter.intValue = newValue;
      } else configurableParameter.doubleVal = newValue
      if(configurableParameter.hasOwnProperty("nonSetParameter")) delete configurableParameter.nonSetParameter;
      sendNewParameter(configurableParameter);
  };

  {/*currently working for intValue, doubleVal und stringval*/}
  const deleteTextfieldParameter = (parameterIndex) => {
    let configurableParameter = {...configData.parameters[parameterIndex]};
    if(configurableParameter.hasOwnProperty("nonSetParameter")) return;
    else if(configurableParameter.hasOwnProperty("intValue")) delete configurableParameter.intValue;
    else if(configurableParameter.hasOwnProperty("doubleVal")) delete configurableParameter.doubleVal;
    else if(configurableParameter.hasOwnProperty("stringval")) delete configurableParameter.stringval;
    configurableParameter['nonSetParameter'] = {};
    sendNewParameter(configurableParameter);
  }

  const handleTextfieldInput = (e, parameterIndex, configGroup) => {
   changeParameterValue(parameterIndex, e.target.value);
   if(delay === -1) setDelay(parameterIndex);
  }
  const sendNumericalTextfieldInput = (input) => {
    const parameterIndex = delay;
    if (input === ""){
        deleteTextfieldParameter(parameterIndex);
    } //else -> not to delete but to update
    else if (configData.parameters[parameterIndex].paramType === 'STRING') {
        sendStringTextfieldInput(input, parameterIndex);
    } else if(checkNumericalInput(input, configData.parameters[parameterIndex]) === "") {
          sendNumericalParameter(input, parameterIndex);
    }
    setDelay(-1);
  };

  const sendStringTextfieldInput = (newValue, parameterIndex) => {
       let configurableParameter = {...configData.parameters[parameterIndex]};
       configurableParameter.stringval = newValue;
       if(configurableParameter.hasOwnProperty("nonSetParameter")) delete configurableParameter.nonSetParameter;
       sendNewParameter(configurableParameter);
  };


  //checks if the input is empty (no problem), a number, an integer if it should be and within the bounds
  //returns "" if the input is okay, the errormessage if there is a problem.
  const checkNumericalInput = (input, configurableParameter) => {
      if (input === "" || input === " ") return "";
      if(isNaN(input)) return 'not a number';
      const value = parseFloat(input);
      if(configurableParameter.paramType === `INTEGER` && !Number.isInteger(value)) return `needs to be an integer`;
      if(configurableParameter.hasOwnProperty("min")){
          let min = configurableParameter.min.hasOwnProperty("intValue") ? configurableParameter.min.intValue : configurableParameter.min.doubleValue;
          //configGroup.min.intValue
          if(min > value) return `needs to be >= to the minimum ${min}`;
      }
      if(configurableParameter.hasOwnProperty("max")){
          let max = configurableParameter.max.hasOwnProperty("intValue") ? configurableParameter.max.intValue : configurableParameter.max.doubleValue;
          if(max < value) return `needs to be <= to the maximum ${max}`;
      }
      return "";
  };

    const handleCategoricalChange = (e, parameterIndex) => {
        changeParameterValue(parameterIndex, e.target.value);
        let changedParameter = {...configData.parameters[parameterIndex]};
        if(e.target.value != ""){
            changedParameter['stringval'] = e.target.value;
            if(changedParameter.hasOwnProperty("nonSetParameter")) delete changedParameter.nonSetParameter;
        } else {
            if(changedParameter.hasOwnProperty("stringval")) delete changedParameter.stringval;
            changedParameter['nonSetParameter'] = {};
        }
        sendNewParameter(changedParameter);
    };
 const handleSubSetChange = (e, parameterIndex, optionIndex) => {
     //changing the state
     setParameterValues((prevParameterValues) => {
         const newParameterValues = [...prevParameterValues];
         newParameterValues[parameterIndex][optionIndex] = e.target.checked;
         return newParameterValues;
     });

     //updating the backend
     let changedParameter = {...configData.parameters[parameterIndex]};
     //if the subSet is empty now
     if(parameterValues[parameterIndex].indexOf(true)===-1){
         if(changedParameter.hasOwnProperty("subSet")) delete changedParameter.subSet;
         changedParameter['nonSetParameter'] = {};
     }
     else  { //subSet is not empty, create subSet
         let elementArray=
             changedParameter.catDomain.catValues.map((value, valueIndex) => {
             if(parameterValues[parameterIndex][valueIndex]) return value;
         });
         elementArray = elementArray.filter((element) => {
             return (element !== undefined && element !== null);
         });
         const subSetArray = {
             ['element']:elementArray
         };
         changedParameter['subSet'] = subSetArray;
         if(changedParameter.hasOwnProperty("nonSetParameter")) delete changedParameter.nonSetParameter;
     }
     sendNewParameter(changedParameter);
 };

 //starts sending of the uploaded file
 const handleFileSubmit = (event, parameterIndex) => {
    event.preventDefault();
    if(!parameterValues[parameterIndex]) return;
    let fileReader = new FileReader();
    fileReader.readAsDataURL(parameterValues[parameterIndex]);
    fileReader.onload = function() {
        let encoded = fileReader.result.toString().replace(/^data:(.*,)?/, '');
        if ((encoded.length % 4) > 0) {
          encoded += '='.repeat(4 - (encoded.length % 4));
        }
        props.onFileUpload(parameterValues[parameterIndex].name, encoded)
    };
 };

 const parameterElement = (configGroup, parameterIndex) => {
     switch(configGroup.paramType) {
         case "DOUBLE":
         case "INTEGER":
             if(configGroup.hasOwnProperty("min") && configGroup.hasOwnProperty("max")) {
                 if(configGroup.paramType === `INTEGER`){

                     return (<Slider
                         sx={{ input: { color: "white" }, width: "70%",
                            '& .MuiSlider-marks': {
                                color: 'white'
                              }
                         }}
                         disabled={!interactionPossible}
                         size = "small"
                         aria-label={configGroup.name}
                         value={parameterValues[parameterIndex] === "" ? configGroup.min.intValue : parameterValues[parameterIndex]}
                         onChange={(e, value) => {
                            changeParameterValue(parameterIndex, value);
                            sendNumericalParameter(value, parameterIndex);
                            }}
                         valueLabelDisplay="on"
                         step={1}
                         min={configGroup.min.intValue}
                         max={configGroup.max.intValue}
                         marks={[{value: configGroup.min.intValue, label: configGroup.min.intValue}, {value: configGroup.max.intValue, label: configGroup.max.intValue}]}
                     />);
                 } else { //has to be DOUBLE
                     return (<Slider
                         sx={{ input: { color: "white" }}}
                         disabled={!interactionPossible}
                         size = "small"
                         aria-label={configGroup.name}
                         value={parameterValues[parameterIndex] === "" ? configGroup.min.doubleVal : parameterValues[parameterIndex]}
                         onChange={(e, value) => {
                             //const roundedValue = value.toFixed(2);
                             changeParameterValue(parameterIndex, value);
                         }}
                         onChangeCommitted={(e) => {
                            sendNumericalParameter(parameterValues[parameterIndex], parameterIndex);
                         }}
                         valueLabelDisplay="on"
                         step={configGroup.hasOwnProperty("stepSize") ? configGroup.stepSize : 0.01}
                         min={configGroup.min.doubleValue}
                         max={configGroup.max.doubleValue}
                         marks={[{value: configGroup.min.doubleValue, label: configGroup.min.doubleValue}, {value: configGroup.max.doubleValue, label: configGroup.max.doubleValue}]}
                     />);
                 }}

             else { //doesnt have min and/or max
                 return (<TextField
                     sx={{ input: { color: "black" } }}
                     size="small"
                     disabled={!interactionPossible}
                     value={parameterValues[parameterIndex]}
                     error={checkNumericalInput(parameterValues[parameterIndex], configGroup) !== ""}
                     helperText={checkNumericalInput(parameterValues[parameterIndex], configGroup)}
                     onChange={(e) => handleTextfieldInput(e, parameterIndex, configGroup)}
                 />);
             }
             break;

         case "CATEGORICAL":
             return (
                 <TextField
                     select
                     disabled={!interactionPossible}
                     size="small"
                     label={"Choose " + configGroup.name}
                     onChange={(e) => handleCategoricalChange(e, parameterIndex)}
                     variant={"outlined"}
                     value={parameterValues[parameterIndex]}
                     sx={{ width: "70%", marginTop:'6pt', backgroundColor:'white'}}
                 >
                 <MenuItem value="">None</MenuItem>
                 {configGroup.catDomain.catValues.map((option, index) => {
                     return (
                         <MenuItem key={index} value={option}>
                             {option}
                         </MenuItem>
                     );
                 })}
             </TextField>);
             break;

         case "SUBSET":
             return (<FormGroup>
                 {configGroup.catDomain.catValues.map((option, optionIndex) => {
                     return  (<FormControlLabel
                         key={optionIndex}
                         control={<Checkbox
                             disabled={!interactionPossible}
                             size="small"
                             checked={parameterValues[parameterIndex][optionIndex]}
                             onChange={(e) => handleSubSetChange(e, parameterIndex, optionIndex)}
                             key={optionIndex}
                         />} label={option} />)
                 })}
             </FormGroup>);

         case "UPLOAD":
            return (<div>
                        <p> current file: {configData.parameters[parameterIndex].hasOwnProperty("stringval") ? configData.parameters[parameterIndex].stringval : "None"} </p>
                        <form onSubmit={(event) => handleFileSubmit(event, parameterIndex)}>
                          <input type="file"
                                multiple={false}
                                accept={configData.parameters[parameterIndex].acceptedFileTypes}
                                onChange={(event) => changeParameterValue(parameterIndex, event.target.files[0])}
                                />
                          <input type="submit" value="Upload data-set"/>
                        </form>
                     </div>);
            break;
         case "STRING":
            return (<TextField
                                 sx={{ input: { color: "black" } }}
                                 size="small"
                                 disabled={!interactionPossible}
                                 value={parameterValues[parameterIndex]}
                                 onChange={(e) => handleTextfieldInput(e, parameterIndex, configGroup)}
                             />);

         default: return <div>unknown parameter type</div>
     }};

  const style = {
    position: "absolute",
    top: "50%",
    left: "50%",
    transform: "translate(-50%, -50%)",
    width: "60%",
    height: "80%",
    backgroundColor: "RGB(242, 242, 242)",
    boxShadow: 24,
    p: 4,
    border: "2px solid #000",
    borderRadius: "8pt",
    overflowX: "auto",
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    overflowY: "scroll",
  };

  if(!(props.open&&configData&&parameterValues)) return;
  return (
    <Modal open={props.open} onClose={handleClose}>
      <Box sx={style}>
        <Typography variant="h4">{props.name}</Typography>
          {configData.parameters.map((configGroup, parameterIndex) => (
              <Box
                  key={parameterIndex}
                  sx={{
                      border: "1pt solid black",
                      borderRadius: "3pt",
                      width: "100%",
                      padding: "5pt",
                      textAlign: "center",
                      position: "relative",
                      margin: "6pt 0 6pt 0",
                      backgroundColor: "white",//"f2f2f2",//"RGB(10, 10, 10, 0.8)",
                      color: "black",//"#FFFFFF",
                  }}
              >
                  <Typography variant="h5" mb={2}>
                      {configGroup.name}
                  </Typography>
                  <Box key={parameterIndex}>
                      <Box
                          sx={{
                              margin: '2pt 2pt 2pt 2pt', //0 0 4pt 0
                              justifyContent: "center",
                              display: "flex",
                              alignItems: "center",
                              color: 'grey'
                          }}
                      >
                          {/*<Typography>{key}</Typography>*/}
                          <Box
                                sx={{
                                         margin: '2pt 2pt 2pt 2pt', //0 0 4pt 0
                                         justifyContent: "center",
                                         display: "flex",
                                         alignItems: "center",
                                         color: 'grey',
                                         width: '90%'
                                }}>
                                {parameterElement(configGroup, parameterIndex)}
                          </Box>
                      </Box>
                  </Box>
              </Box>
          ))}
          <Box sx={{ width: "100%", justifyContent: "center", display: "flex" }}>
              <Button
                  color="error"
                  sx={{ width: "80pt", margin: "8pt" }}
                  variant="outlined"
                  onClick={handleClose}
              >
                  Cancel
              </Button>
              <Button
                  sx={{ width: "80pt", margin: "8pt" }}
                  variant="outlined"
                  onClick={props.onReset}
              >
                  Reset
              </Button>
              <Button
                  color="success"
                  sx={{ width: "80pt", margin: "8pt" }}
                  width={4}
                  variant="contained"
                  onClick={saveConfigData}
              >
                  Save
              </Button>
          </Box>
      </Box>
    </Modal>
  );
};

export default ConfigurationModal;
