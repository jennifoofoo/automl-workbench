import { Network, DataSet } from "vis-network";
import React, { useEffect, useState, useRef} from "react";
import "vis-network/styles/vis-network.css";


var options = {
    autoResize: true,
    height: '100%',
    width: '100%',
    layout: {
        hierarchical: false
    },
    edges: {
        color: '#FFFFFF'
    },
    nodes: {
        color: '#d6b4e7'
    },
    physics: {
        enabled: true,
        barnesHut: {
            springConstant: 0,
            avoidOverlap: 0.4
        }
    }
};


const testRun = {"_id": {"$oid": "65da074c76f1da06f4e765f2"}, "candidate_hash": "305CF9516AA440AB342CDFE4AAB41DE7", "run_id": 1708787531.926681, "candidate": "{\"component\": {\"name\": \"meka.classifiers.multilabel.CCq\", \"providedInterface\": [\"MLClassifier\", \"BasicMLClassifier\", \"ProblemTransformationMethod\"], \"requiredInterface\": [{\"id\": \"W\", \"name\": \"AbstractClassifier\"}], \"parameters\": [{\"name\": \"P\", \"default\": 0.8, \"type\": \"double\", \"min\": 0, \"max\": 0}]}, \"parameterValues\": {\"P\": 0.0}, \"satisfactionOfRequiredInterfaces\": {\"W\": {\"component\": {\"name\": \"weka.classifiers.rules.JRip\", \"providedInterface\": [\"AbstractClassifier\", \"Classifier\", \"BaseClassifier\", \"WeightedInstancesHandler\"], \"requiredInterface\": [], \"parameters\": [{\"name\": \"N\", \"default\": 2.0, \"type\": \"double\", \"min\": 1, \"max\": 5}, {\"name\": \"E\", \"default\": \"false\", \"type\": \"boolean\"}, {\"name\": \"P\", \"default\": \"false\", \"type\": \"boolean\"}, {\"name\": \"O\", \"default\": 2.0, \"type\": \"int\", \"min\": 1, \"max\": 5}, {\"name\": \"F\", \"default\": \"3\", \"type\": \"cat\", \"values\": [\"1\", \"2\", \"3\", \"4\", \"5\"]}]}, \"parameterValues\": {\"N\": 2.3530537854416904, \"E\": false, \"P\": true, \"O\": 5, \"F\": \"2\"}, \"satisfactionOfRequiredInterfaces\": {}}}}", "candidate_id": 0, "status": "CRASH_ONFIT", "scores": {}, "current_run_relative_start_time": 1708787531989, "execution_time": 119, "end_time": 1708787532108}
{/*
    locale: 'en',
    locales: locales,
    clickToUse: false,
    configure: {...},    // defined in the configure module.
    edges: {...},        // defined in the edges module.
    nodes: {...},        // defined in the nodes module.
    groups: {...},       // defined in the groups module.
    layout: {...},       // defined in the layout module.
    interaction: {...},  // defined in the interaction module.
    manipulation: {...}, // defined in the manipulation module.
    physics: {...},      // defined in the physics module.
    */}

const SearchSpaceGraph = ({divId, nodes, edges, selectedNode, onNodeSelected}) => {

    const [seletedNodeID, setSelectedNodeID] = useState(0);
    const visJsRef = useRef(null);



    useEffect(() => {

        if(visJsRef.current && nodes && edges) {

            const network =
            new Network(visJsRef.current, {edges, nodes}, options);
            network.on("click", (event) => {
                if(event.nodes.length !== 0){
                    onNodeSelected(event.nodes[0])
                }});
        }

        // Use `network` here to configure events, etc
    }, [visJsRef, nodes, edges]);



    return <div ref={visJsRef} id={divId} style={{height: '100%', width: '100%'}}/>;
};

export default SearchSpaceGraph;