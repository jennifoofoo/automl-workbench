import React, {createContext, useContext, useState} from "react";
import { Container, Grid } from "@mui/material";
import ConfigurationContainer from "../components/Configurator/Container/ConfigurationContainer";
import RunningContainer from "../components/Runs/RunningComponent/RunningContainer";
import FinishedRunsContainer from "../components/Runs/FinishedRunsComponent/Container/FinishedRunsContainer";
import {ToastContainer} from "react-toastify";
import 'react-toastify/dist/ReactToastify.css';


const Dashboard = () => {
    const [mostRecentRun, setMostRecentRun] = useState({})
    return (
      <div>
        <Container>
          <Grid container my={3} rowSpacing={0} columnSpacing={4}>
            <Grid
                item
                sx={{ borderRight: 1, borderColor: "grey.300" }}
                xs={12}
                sm={6}
                md={4}
                lg={4}
                xl={4}
                bgcolor="secondary"
                mb={2}
            >
                    <ConfigurationContainer
                        mostRecentRun={mostRecentRun}
                    />
            </Grid>

            <Grid
                item
                xs={12}
                sm={6}
                md={4}
                lg={4}
                xl={4}
                bgcolor="secondary"
                sx={{ borderRight: 1, borderColor: "grey.300" }}
            >
              <RunningContainer
                  name={"Currently Running"}
                  onSetMostRecentRun={setMostRecentRun}
              />
            </Grid>

            <Grid item xs={12} sm={6} md={4} lg={4} xl={4} bgcolor="secondary">
              <FinishedRunsContainer
                  onSetMostRecentRun={setMostRecentRun}
              />
            </Grid>
          </Grid>
        </Container>
        <ToastContainer
            position="top-right"
            autoClose={5000}
            hideProgressBar={true}
            newestOnTop={true}
            closeOnClick
            rtl={false}
            pauseOnFocusLoss
            draggable
            pauseOnHover
            theme="light"
        />
      </div>
  );
};
export default Dashboard;
