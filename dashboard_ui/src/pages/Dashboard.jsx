import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toPng } from "html-to-image";
import DateRanger from "../components/DateRanger";
import RefreshButton from "../components/RefreshButton";
import ResetButton from "../components/ResetButton";
import StatusHolder from "../components/StatusHolder";
import Loader from "../components/Loader";
import SelectProcessModal from "../components/SelectProcessModal";

import SystemMetrics from "../components/SystemMetrics";
import OmniDocsViewCard from "../components/OmniDocsViewCard";
import ExtractionDetailsCard from "../components/ExtractionDetailsCard";
import ProcessingDetailsCard from "../components/ProcessingDetailsCard";

import { DATE_INTERVAL, ENABLE_LOADING, LOADING_RANGE } from "../utils/Config";
import { fetchDashboardDetails } from "../api/APICalling";

const Dashboard = () => {
  const [loading, setLoading] = useState(ENABLE_LOADING);
  const [showNull, setShowNull] = useState(true);
  const headerRef = useRef(null);
  const [modalVisibleProcess, setModalVisibleProcess] = useState(false);
  const navigate = useNavigate();

  const handleSelectProcess = (selected) => {
    setModalVisibleProcess(false);
  };

  const handleDownload = async () => {
    if (headerRef.current) {
      try {
        const dataUrl = await toPng(headerRef.current);
        const link = document.createElement("a");
        link.download = "dashboard-snapshot.png";
        link.href = dataUrl;
        link.click();
      } catch (error) {
        console.error("Failed to download image", error);
      }
    }
  };

  // useEffect(() => {
  //   if (ENABLE_LOADING) {
  //     const timer = setTimeout(() => {
  //       setLoading(false);
  //     }, LOADING_RANGE * 1000);
  //     return () => clearTimeout(timer);
  //   }
  // }, []);

  useEffect(() => {
    const loadDashboardDetails = async () => {
      try {
        const fromDate = "2025-06-26";
        const toDate = "2025-06-30";
        const filterType = "all";

        const dashboardData = await fetchDashboardDetails(
          fromDate,
          toDate,
          filterType
        );
        console.log("Dashboard API data:", dashboardData);
      } catch (error) {
        console.error("Failed to load dashboard details", error);
      } finally {
        setLoading(false);
      }
    };

    loadDashboardDetails();
  }, []);

  return (
    <>
      <div ref={headerRef} className="bg-white p-1">
        <div className="flex flex-row items-center justify-between mb-2">
          <StatusHolder />
          <div className="hidden md:block">
            <div className="flex flex-row items-center space-x-3">
              <DateRanger DATE_INTERVAL={DATE_INTERVAL} />
              <RefreshButton
                onRefresh={() => console.log("Refreshing data...")}
              />
              <ResetButton onReset={() => console.log("Reset clicked")} />
            </div>
          </div>
        </div>

        <div onDoubleClick={handleDownload} className="pt-1">
          <div>
            {loading ? (
              <Loader />
            ) : (
              <>
                <div className="flex items-center justify-between p-2 rounded-t-md bg-white border border-gray-200">
                  <SystemMetrics
                    processName="Production"
                    memoryUsage="68%"
                    cpuUsage="42%"
                    livenessStatus="Healthy"
                    onProcessClick={() => setModalVisibleProcess(true)}
                    onNavigateToSettings={() => navigate("/settings")}
                  />
                  <div className="flex items-center space-x-2">
                    <label className="flex items-center space-x-1 text-xs text-gray-700">
                      <input
                        type="checkbox"
                        checked={showNull}
                        onChange={(e) => setShowNull(e.target.checked)}
                        className="h-3 w-3 hover:cursor-pointer"
                      />
                      <span>Show Null</span>
                    </label>
                  </div>
                </div>
                <div className="flex flex-col md:flex-row">
                  <OmniDocsViewCard showNull={showNull} />
                  <ExtractionDetailsCard showNull={showNull} />
                  <ProcessingDetailsCard />
                </div>
              </>
            )}
          </div>
        </div>
      </div>
      <SelectProcessModal
        visible={modalVisibleProcess}
        onConfirm={handleSelectProcess}
        onCancel={() => setModalVisibleProcess(false)}
      />
    </>
  );
};

export default Dashboard;
