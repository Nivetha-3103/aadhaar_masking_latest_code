import { AgGridReact } from "ag-grid-react";
import { AllCommunityModule, ModuleRegistry } from "ag-grid-community";

ModuleRegistry.registerModules([AllCommunityModule]);

const TablePreview = ({ gridRef, rowData, columnDefs }) => {
  return (
    <div className="ag-theme-alpine" style={{ height: "408px", width: "100%" }}>
      <AgGridReact
        ref={gridRef}
        rowData={rowData}
        columnDefs={columnDefs}
        defaultColDef={{ resizable: true }}
        pagination={true}
        paginationPageSize={10}
        paginationPageSizeSelector={[10, 20, 50, 100]}
        rowHeight={33}
        headerHeight={33}
      />
    </div>
  );
};

export default TablePreview;
