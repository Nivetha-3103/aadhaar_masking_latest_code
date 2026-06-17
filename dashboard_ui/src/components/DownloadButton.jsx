import { useState } from "react";
import { Download } from "lucide-react";
import * as XLSX from "xlsx";
import { saveAs } from "file-saver";

const DownloadButton = ({ gridRef }) => {
  const [showMenu, setShowMenu] = useState(false);

  const handleDownloadCsv = () => {
    if (gridRef.current) {
      gridRef.current.api.exportDataAsCsv();
    }
    setShowMenu(false);
  };

  const handleDownloadExcel = () => {
    if (gridRef.current) {
      const rowData = [];
      gridRef.current.api.forEachNode((node) => rowData.push(node.data));

      const worksheet = XLSX.utils.json_to_sheet(rowData);
      const workbook = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(workbook, worksheet, "Sheet1");

      const excelBuffer = XLSX.write(workbook, {
        bookType: "xlsx",
        type: "array",
      });
      const data = new Blob([excelBuffer], {
        type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      });
      saveAs(data, "data.xlsx");
    }
    setShowMenu(false);
  };

  return (
    <div className="relative inline-block">
      <button
        onClick={() => setShowMenu(!showMenu)}
        className="flex items-center border border-red-600 text-red-700 hover:text-red-800 hover:border-red-800 font-medium text-xs px-2 py-0.5 rounded hover:cursor-pointer"
      >
        <Download className="mr-1" size={14} />
        Export
      </button>
      {showMenu && (
        <div className="absolute right-0 mt-1 w-32 bg-white border border-gray-200 rounded shadow z-10">
          <button
            onClick={handleDownloadCsv}
            className="block w-full text-left px-3 py-1 text-xs hover:bg-red-50"
          >
            Save as CSV
          </button>
          <button
            onClick={handleDownloadExcel}
            className="block w-full text-left px-3 py-1 text-xs hover:bg-red-50"
          >
            Save as Excel
          </button>
        </div>
      )}
    </div>
  );
};

export default DownloadButton;
