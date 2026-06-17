const Cards = ({ stats }) => {
  const cardStyle =
    "flex-1 bg-white border-r border-gray-200 px-4 py-3 text-center last:border-r-0 flex flex-col justify-center items-center";

  return (
    <div className="w-full flex border border-gray-300 bg-white rounded-0g h-44">
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium mb-1">Process Liveness</p>
        <p className="text-gray-900 text-xl font-bold">{stats.processLiveness}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium mb-1">Memory Utilization</p>
        <p className="text-gray-900 text-xl font-bold">{stats.memoryUtilization}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium mb-1">CPU Utilization</p>
        <p className="text-gray-900 text-xl font-bold">{stats.cpuUtilization}</p>
      </div>
    </div>
  );
};

export default Cards;
