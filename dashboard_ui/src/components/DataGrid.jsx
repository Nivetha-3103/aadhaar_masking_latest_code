const DataGrid = ({
  title,
  totalFiles,
  data = [],
  showNull = true,
  gridCols = 3,
  showExtraData = false,
}) => {
  const filteredData = data.filter((item) => showNull || item.type !== "NULL");

  const gridColsMap = {
    1: "grid-cols-1",
    2: "grid-cols-2",
    3: "grid-cols-3",
    4: "grid-cols-4",
    5: "grid-cols-5",
    6: "grid-cols-6",
    7: "grid-cols-7",
    8: "grid-cols-8",
    9: "grid-cols-9",
    10: "grid-cols-10",
    11: "grid-cols-11",
    12: "grid-cols-12",
  };

  const gridClass = gridColsMap[gridCols] || "grid-cols-3"; // fallback to 3

  return (
    <div>
      <div className="bg-gray-100 px-2 py-0.5 mb-2 flex flex-row items-center justify-between font-medium">
        <h2 className="text-xs truncate" title={title}>
          {title}
        </h2>
        <h2 className="text-xs truncate" title={`Total files: ${totalFiles}`}>
          Total files:{" "}
          <span className="hover:cursor-pointer hover:text-red-700">
            {totalFiles}
          </span>
        </h2>
      </div>

      <div className={`grid ${gridClass} px-2 gap-2 text-[11px] mb-2`}>
        {filteredData.map(({ type, count, extra }) => (
          <h2
            key={type}
            className="truncate"
            title={
              showExtraData
                ? `${type}: ${count} [${extra}]`
                : `${type}: ${count}`
            }
          >
            <span className="font-medium">{type}</span>: {count}
            {showExtraData && extra && (
              <span>
                {" "}
                [<span className="text-red-700">{extra}</span>]
              </span>
            )}
          </h2>
        ))}
      </div>
    </div>
  );
};

export default DataGrid;
