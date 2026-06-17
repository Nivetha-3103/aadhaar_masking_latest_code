import { RotateCcw } from "lucide-react";

const ResetButton = ({ onReset }) => {
  return (
    <button
      onClick={onReset}
      className="flex items-center border border-red-600 text-red-700 hover:text-red-800 hover:border-red-800 font-medium text-xs px-2 py-0.5 rounded hover:cursor-pointer"
    >
      <RotateCcw className="mr-1" size={14} />
      Reset
    </button>
  );
};

export default ResetButton;
