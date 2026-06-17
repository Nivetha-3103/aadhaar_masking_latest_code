import { useEffect, useRef, useState, useMemo } from "react";
import BackButton from "../components/BackButton";
import DateRanger from "../components/DateRanger";
import RefreshButton from "../components/RefreshButton";
import ResetButton from "../components/ResetButton";
import StatusHolder from "../components/StatusHolder";
import TablePreview from "../components/TablePreview";
import { ENABLE_LOADING, LOADING_RANGE, MONTH_RANGE } from "../utils/Config";
import Loader from "../components/Loader";
import DownloadButton from "../components/DownloadButton";
import Cards from "../components/Cards";

const MonthWise = () => {
  const [loading, setLoading] = useState(ENABLE_LOADING);
  const gridRef = useRef(null);

  const summaryStats = {
    viewCount: 30000,
    downloadCount: 10000,
    identificationCount: 0,
    maskingCount: 60736,
    outputCount: 101216,
    uploadCount: 6000,
    localDeleteCount: 6000,
  };

  const tableData = useMemo(
    () => [
      {
        date: "30-06-2025",
        omniDocsViewCount: 6000,
        omniDocsDownloadCount: 2000,
        identificationCount: 0,
        maskingCount: 12656,
        outputCount: 20360,
        uploadCount: 0,
        localDeleteCount: 0,
      },
      {
        date: "29-06-2025",
        omniDocsViewCount: 6000,
        omniDocsDownloadCount: 2000,
        identificationCount: 0,
        maskingCount: 11976,
        outputCount: 20792,
        uploadCount: 0,
        localDeleteCount: 0,
      },
      {
        date: "28-06-2025",
        omniDocsViewCount: 6000,
        omniDocsDownloadCount: 2000,
        identificationCount: 0,
        maskingCount: 12072,
        outputCount: 19848,
        uploadCount: 6000,
        localDeleteCount: 6000,
      },
      {
        date: "27-06-2025",
        omniDocsViewCount: 6000,
        omniDocsDownloadCount: 2000,
        identificationCount: 0,
        maskingCount: 12016,
        outputCount: 20056,
        uploadCount: 0,
        localDeleteCount: 0,
      },
      {
        date: "26-06-2025",
        omniDocsViewCount: 6000,
        omniDocsDownloadCount: 2000,
        identificationCount: 0,
        maskingCount: 12016,
        outputCount: 20160,
        uploadCount: 0,
        localDeleteCount: 0,
      },
    ],
    []
  );

  const columnDefs = useMemo(
    () => [
      { headerName: "Date", field: "date", width: 150},
      { headerName: "OmniDocs View Count", field: "omniDocsViewCount", width: 200 },
      { headerName: "OmniDocs Download Count", field: "omniDocsDownloadCount", width: 220 },
      { headerName: "Identification Count", field: "identificationCount", width: 180 },
      { headerName: "Masking Count", field: "maskingCount", width: 150 },
      { headerName: "Output Count", field: "outputCount", width: 150 },
      { headerName: "Upload Count", field: "uploadCount", width: 150 },
      { headerName: "Local Delete Count", field: "localDeleteCount", width: 180 },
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
    <>
      <div className="p-1">
        <div className="flex flex-row items-center justify-between">
          <StatusHolder />
          <div className="hidden md:block">
            <div className="flex flex-row items-center space-x-3">
              <DateRanger DATE_INTERVAL={MONTH_RANGE} />
              <RefreshButton
                onRefresh={() => {
                  console.log("Refreshing data...");
                }}
              />
              <DownloadButton gridRef={gridRef} />
            
              <ResetButton
                onReset={() => {
                  console.log("Reset clicked");
                }}
              />
              <BackButton />
            </div>
          </div>
        </div>
        <Cards stats={summaryStats} />

        <div className="pt-4">
          {loading ? (
            <Loader />
          ) : (
            <TablePreview
              gridRef={gridRef}
              rowData={tableData}
              columnDefs={columnDefs}
            />
          )}
        </div>
      </div>
    </>
  );
};

export default MonthWise;