import { useEffect, useMemo, useRef, useState } from "react";
import BackButton from "../components/BackButton";
import DateRanger from "../components/DateRanger";
import RefreshButton from "../components/RefreshButton";
import ResetButton from "../components/ResetButton";
import StatusHolder from "../components/StatusHolder";
import TablePreview from "../components/TablePreview";
import { DATE_INTERVAL, ENABLE_LOADING, LOADING_RANGE } from "../utils/Config";
import Loader from "../components/Loader";
import DownloadButton from "../components/DownloadButton";

const Documents = () => {
  const [loading, setLoading] = useState(ENABLE_LOADING);
  const gridRef = useRef(null);

  const rowData = useMemo(
    () => [
      {
        documentIndex: 860000,
        proposalNumber: "PRP4000",
        policyNumber: "POL1000",
        applicationNumber: "APP10000",
        claimNumber: "CLM3000",
        fileName: "document_860000.zip",
        documentType: "Letter",
        sourceSystem: "SYS8",
        status: "Completed",
      },
      {
        documentIndex: 860001,
        proposalNumber: "PRP4001",
        policyNumber: "POL1001",
        applicationNumber: "APP10001",
        claimNumber: "CLM3001",
        fileName: "document_860001.zip",
        documentType: "Claim",
        sourceSystem: "SYS1",
        status: "Completed",
      },
      {
        documentIndex: 860002,
        proposalNumber: "PRP4002",
        policyNumber: "POL1002",
        applicationNumber: "APP10002",
        claimNumber: "CLM3002",
        fileName: "document_860002.png",
        documentType: "Form",
        sourceSystem: "SYS4",
        status: "Completed",
      },
      {
        documentIndex: 860003,
        proposalNumber: "PRP4003",
        policyNumber: "POL1003",
        applicationNumber: "APP10003",
        claimNumber: "CLM3003",
        fileName: "document_860003.7z",
        documentType: "Form",
        sourceSystem: "SYS5",
        status: "Completed",
      },
      {
        documentIndex: 860004,
        proposalNumber: "PRP4004",
        policyNumber: "POL1004",
        applicationNumber: "APP10004",
        claimNumber: "CLM3004",
        fileName: "document_860004.jpg",
        documentType: "Form",
        sourceSystem: "SYS4",
        status: "Completed",
      },
      {
        documentIndex: 860005,
        proposalNumber: "PRP4005",
        policyNumber: "POL1005",
        applicationNumber: "APP10005",
        claimNumber: "CLM3005",
        fileName: "document_860005.tiff",
        documentType: "Form",
        sourceSystem: "SYS9",
        status: "Completed",
      },
      {
        documentIndex: 860000,
        proposalNumber: "PRP4000",
        policyNumber: "POL1000",
        applicationNumber: "APP10000",
        claimNumber: "CLM3000",
        fileName: "document_860000.zip",
        documentType: "Letter",
        sourceSystem: "SYS8",
        status: "Completed",
      },
      {
        documentIndex: 860001,
        proposalNumber: "PRP4001",
        policyNumber: "POL1001",
        applicationNumber: "APP10001",
        claimNumber: "CLM3001",
        fileName: "document_860001.zip",
        documentType: "Claim",
        sourceSystem: "SYS1",
        status: "Completed",
      },
      {
        documentIndex: 860002,
        proposalNumber: "PRP4002",
        policyNumber: "POL1002",
        applicationNumber: "APP10002",
        claimNumber: "CLM3002",
        fileName: "document_860002.png",
        documentType: "Form",
        sourceSystem: "SYS4",
        status: "Completed",
      },
      {
        documentIndex: 860003,
        proposalNumber: "PRP4003",
        policyNumber: "POL1003",
        applicationNumber: "APP10003",
        claimNumber: "CLM3003",
        fileName: "document_860003.7z",
        documentType: "Form",
        sourceSystem: "SYS5",
        status: "Completed",
      },
      {
        documentIndex: 860004,
        proposalNumber: "PRP4004",
        policyNumber: "POL1004",
        applicationNumber: "APP10004",
        claimNumber: "CLM3004",
        fileName: "document_860004.jpg",
        documentType: "Form",
        sourceSystem: "SYS4",
        status: "Completed",
      },
      {
        documentIndex: 860005,
        proposalNumber: "PRP4005",
        policyNumber: "POL1005",
        applicationNumber: "APP10005",
        claimNumber: "CLM3005",
        fileName: "document_860005.tiff",
        documentType: "Form",
        sourceSystem: "SYS9",
        status: "Completed",
      },
    ],
    []
  );

  const columnDefs = useMemo(
    () => [
      { headerName: "Document Index", field: "documentIndex", width: 150 },
      { headerName: "Proposal Number", field: "proposalNumber", width: 150 },
      { headerName: "Policy Number", field: "policyNumber", width: 150 },
      {
        headerName: "Application Number",
        field: "applicationNumber",
        width: 170,
      },
      { headerName: "Claim Number", field: "claimNumber", width: 150 },
      { headerName: "File Name", field: "fileName", width: 250 },
      { headerName: "Status", field: "status", width: 120 },
      { headerName: "Document Type", field: "documentType", width: 120 },
      { headerName: "Source System", field: "sourceSystem", width: 120 },
    ],
    []
  );

  useEffect(() => {
    if (ENABLE_LOADING) {
      const timer = setTimeout(() => {
        setLoading(false);
      }, LOADING_RANGE * 1000);
      return () => clearTimeout(timer);
    }
  }, []);

  return (
    <div className="p-1">
      <div className="flex flex-row items-center justify-between">
        <StatusHolder />
        <div className="hidden md:block">
          <div className="flex flex-row items-center space-x-3">
            <DateRanger DATE_INTERVAL={DATE_INTERVAL} />
            <DownloadButton gridRef={gridRef} />
            <RefreshButton
              onRefresh={() => {
                console.log("Refreshing data...");
              }}
            />
            <ResetButton
              onReset={() => {
                console.log("Reset clicked");
              }}
            />
            <BackButton />
          </div>
        </div>
      </div>
      <div className="pt-4">
        {loading ? (
          <Loader />
        ) : (
          <TablePreview
            gridRef={gridRef}
            rowData={rowData}
            columnDefs={columnDefs}
          />
        )}
      </div>
    </div>
  );
};

export default Documents;
