import { RefreshCcw } from "lucide-react";
import { AUTO_REFRESH } from "../utils/Config";
import { Tooltip } from "antd";

const RefreshButton = ({ onRefresh }) => {
  const refreshRate = AUTO_REFRESH / 60;
  const message = `Auto-refresh every ${refreshRate} minute${
    refreshRate !== 1 ? "s" : ""
  }`;

  return (
    <Tooltip title={message} placement="bottom">
      <button
        onClick={onRefresh}
        className="flex items-center border border-red-600 text-red-700 hover:text-red-800 hover:border-red-800 font-medium text-xs px-2 py-0.5 rounded hover:cursor-pointer"
      >
        <RefreshCcw className="mr-1" size={14} />
        Refresh
      </button>
    </Tooltip>
  );
};

export default RefreshButton;
