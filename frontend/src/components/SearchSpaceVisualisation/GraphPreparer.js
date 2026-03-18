import SearchSpaceGraph from "./SearchSpaceGraph";
import {useEffect, useState} from "react";

const GraphPreparer = ({divId, visualisation, selectedNode, onNodeSelected, mostRecentRun}) => {
    const [edges, setEdges] = useState([]);
    const [nodes, setNodes] = useState([]);

    useEffect(() => {
        setEdges(preparedEdges(visualisation.component_graph.edges));
        setNodes(visualisation.component_graph.nodes);
    }, [visualisation]);
    const preparedEdges = (edges) => {
        let preparedEdgeList = edges.map((edge) => ({...edge, value : 1}));
        if(true) {
        const idNodeTo = "meka.classifiers.multilabel.DBPNN"
        const idNodeFrom = "meka.classifiers.multilabel.meta.BaggingML"
        const index = preparedEdgeList.findIndex(edge => edge.from === idNodeFrom || edge.to === idNodeFrom); // && edge.to === idNodeTo
        if (index !== -1) {
            preparedEdgeList[index] = {from: idNodeFrom, to: idNodeTo, value: 8};
        }
        }
        return preparedEdgeList;
    };

    const selectEdgeWeightsFromComponent = (parentName, component) => {
        addWeightToEdge(parentName, component.name);
        for (const componentKey in component.satisfactionOfRequiredInterfaces) {
            const subcomponent = component.satisfactionOfRequiredInterfaces[componentKey];
            selectEdgeWeightsFromComponent(component.name, subcomponent);
        }
    };

    const addWeights = () => {
        return;
        if (mostRecentRun && (mostRecentRun.candidate.component.name === visualisation.label || visualisation.label in mostRecentRun.component.providedInterface)) {
            for (const componentKey in mostRecentRun.component.satisfactionOfRequiredInterfaces) {
                const subcomponent = mostRecentRun.component.satisfactionOfRequiredInterfaces[componentKey];
                selectEdgeWeightsFromComponent(mostRecentRun.component.name, subcomponent);
            }
        }
    };



    const addWeightToEdge = (idNodeFrom, idNodeTo) => {
        /*
        const index = visEdges.findIndex(edge => edge.from === idNodeFrom && edge.to === idNodeTo);
        if (index !== -1) {
            const updatedEdge = {from: idNodeFrom, to: idNodeTo, value: 8};
            const updatedVisEdges = [...visEdges];
            updatedVisEdges[index] = updatedEdge;
            setVisEdges(updatedVisEdges);
        }

         */
    };
    return(
        <SearchSpaceGraph
            divId={divId}
            nodes={nodes}
            edges={edges}
            selectedNode={selectedNode}
            onNodeSelected={onNodeSelected}
            />
    );



};

export default GraphPreparer;

