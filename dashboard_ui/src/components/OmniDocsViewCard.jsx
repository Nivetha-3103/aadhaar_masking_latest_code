import DataGrid from "./DataGrid";

const OmniDocsViewCard = ({ showNull }) => {
  const fileTypesData = [
    { type: "ZIP", count: 120 },
    { type: "MSG", count: 85 },
    { type: "PNG", count: 300 },
    { type: "JPG", count: 250 },
    { type: "JPEG", count: 90 },
    { type: "TIF", count: 40 },
    { type: "TIFF", count: 55 },
    { type: "GIF", count: 70 },
    { type: "RAR", count: 15 },
    { type: "7z", count: 20 },
    { type: "XLS", count: 20 },
    { type: "XLSX", count: 20 },
  ];

  const statusData = [
    { type: "Yet to start", count: 120 },
    { type: "Inprogress", count: 120 },
    { type: "Completed", count: 120 },
    { type: "Failed", count: 120 },
    { type: "NULL", count: 120 },
  ];

  return (
    <div className="flex-1 md:basis-[35%] bg-white rounded-bl-sm p-3 border-l border-r border-b border-gray-200">
      <div className="flex flex-row items-center justify-between mb-2">
        <h2 className="text-sm text-red-700 font-medium truncate" title="OmniDocs View">
          OmniDocs View
        </h2>
        <h2 className="text-sm text-gray-700 font-medium truncate" title="Total files: 1000">
          Total files:{" "}
          <span className="hover:cursor-pointer hover:text-red-700">1000</span>
        </h2>
      </div>

      <DataGrid
        title="Files wise Count"
        totalFiles={1000}
        data={fileTypesData}
        showNull={showNull}
        gridCols={6}
      />

      <DataGrid
        title="Download Status"
        totalFiles={1500}
        data={statusData}
        showNull={showNull}
        gridCols={3}
      />

      <div className="flex flex-row items-center justify-between mb-2">
        <h2 className="text-sm text-red-700 font-medium truncate" title="File Details">
          File Details
        </h2>
        <h2 className="text-sm text-gray-700 font-medium truncate" title="Total files: 1000">
          Total files:{" "}
          <span className="hover:cursor-pointer hover:text-red-700">1000</span>
        </h2>
      </div>

      <DataGrid
        title="OmniDoc's Upload Status"
        totalFiles={1500}
        data={statusData}
        showNull={showNull}
        gridCols={3}
      />

      <DataGrid
        title="Local Delete Status"
        totalFiles={1500}
        data={statusData}
        showNull={showNull}
        gridCols={3}
      />
    </div>
  );
};

export default OmniDocsViewCard;