import { Cpu, MemoryStick, HeartPulse, Settings } from "lucide-react";

const SystemMetrics = ({ 
  processName = "Production",
  memoryUsage = "68%",
  cpuUsage = "42%",
  livenessStatus = "Healthy",
  onProcessClick,
  onNavigateToSettings
}) => {
  return (
    <div className="flex flex-row flex-wrap space-x-3 items-center text-sm">
      <div className="flex items-center space-x-1">
        <Settings size={14} className="text-red-700" />
        <span className="font-medium text-red-700">Process:</span>
        <span
          className="text-black hover:cursor-pointer"
          onClick={onProcessClick}
        >
          {processName}
        </span>
      </div>
      <p className="text-gray-400">|</p>
      <div className="flex items-center space-x-1">
        <MemoryStick size={14} className="text-red-700" />
        <span className="font-medium text-red-700">Memory:</span>
        <span
          className="text-black hover:cursor-pointer"
          onClick={onNavigateToSettings}
        >
          {memoryUsage}
        </span>
      </div>
      <p className="text-gray-400">|</p>
      <div className="flex items-center space-x-1">
        <Cpu size={14} className="text-red-700" />
        <span className="font-medium text-red-700">CPU:</span>
        <span
          className="text-black hover:cursor-pointer"
          onClick={onNavigateToSettings}
        >
          {cpuUsage}
        </span>
      </div>
      <p className="text-gray-400">|</p>
      <div className="flex items-center space-x-1">
        <HeartPulse size={14} className="text-red-700" />
        <span className="font-medium text-red-700">Liveness:</span>
        <span
          className="text-green-600 font-medium hover:cursor-pointer"
          onClick={onNavigateToSettings}
        >
          {livenessStatus}
        </span>
      </div>
    </div>
  );
};

export default SystemMetrics;