import DataGrid from "./DataGrid";

const ExtractionDetailsCard = ({ showNull }) => {
  const fileTypesWithExtraData = [
    { type: "ZIP", count: 120, extra: 100000 },
    { type: "MSG", count: 85, extra: 90000 },
    { type: "PNG", count: 300, extra: 150000 },
    { type: "JPG", count: 250, extra: 120000 },
    { type: "JPEG", count: 90, extra: 50000 },
    { type: "TIF", count: 40, extra: 25000 },
    { type: "TIFF", count: 55, extra: 40000 },
    { type: "GIF", count: 70, extra: 30000 },
    { type: "RAR", count: 15, extra: 10000 },
    { type: "7z", count: 20, extra: 12000 },
  ];

  const identificationData = [
    { type: "Yet to start", count: 120 },
    { type: "Inprogress", count: 120 },
    { type: "Aadhaar Found", count: 120 },
    { type: "Aadhaar Not Found", count: 120 },
    { type: "Failed", count: 120 },
    { type: "NULL", count: 120 },
  ];

  const outputGenerationData = [
    { type: "Yet to start", count: 120 },
    { type: "Inprogress", count: 120 },
    { type: "Completed", count: 120 },
    { type: "Failed", count: 120 },
    { type: "NULL", count: 120 },
  ];

  return (
    <div className="flex-1 md:basis-[35%] bg-white p-3 border-r border-b border-gray-200">
      <div className="flex flex-row items-center justify-between mb-2">
        <h2 className="text-sm text-red-700 font-medium truncate" title="Extraction Details">
          Extraction Details
        </h2>
        <h2 className="text-sm text-gray-700 font-medium truncate" title="Total files: 1500">
          Total files:{" "}
          <span className="hover:cursor-pointer hover:text-red-700">1500</span>
        </h2>
      </div>

      <DataGrid
        title="Files wise Count"
        totalFiles={1500}
        data={fileTypesWithExtraData}
        showNull={showNull}
        gridCols={4}
        showExtraData={true}
      />

      <DataGrid
        title="Identification (Yolo)"
        totalFiles={1500}
        data={identificationData}
        showNull={showNull}
        // gridCols={3}
      />

      <DataGrid
        title="Masking (LayoutLM, Paddle)"
        totalFiles={1500}
        data={identificationData}
        showNull={showNull}
        // gridCols={3}
      />

      <DataGrid
        title="Output Generation"
        totalFiles={1500}
        data={outputGenerationData}
        showNull={showNull}
        // gridCols={3}
      />
    </div>
  );
};

export default ExtractionDetailsCard;