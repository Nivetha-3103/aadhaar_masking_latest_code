import LineChart from "./LineChart";

const ProcessingDetailsCard = () => {
  const avgTimes = {
    processing: 12.3456,
    extraction: 5.6789,
    identification: 3.4567,
    masking: 2.3456,
    output: 4.5678
  };

  return (
    <div className="flex-1 md:basis-[30%] bg-white rounded-br-sm p-3 border-r border-b border-gray-200">
      <h2 className="text-sm mb-2 text-red-700 font-medium">
        Overall Processing Details
      </h2>
      <hr className="mt-3 mb-3 bg-gray-200 text-gray-200" />
      <ul className="text-xs mb-3 space-y-1">
        <li className="flex justify-between">
          <span>Avg Processing Time:</span>
          <span className="font-medium">
            {avgTimes.processing.toFixed(2)} sec
          </span>
        </li>
        <li className="flex justify-between">
          <span>Avg Extraction Time:</span>
          <span className="font-medium">
            {avgTimes.extraction.toFixed(2)} sec
          </span>
        </li>
        <li className="flex justify-between">
          <span>Avg Identification Time:</span>
          <span className="font-medium">
            {avgTimes.identification.toFixed(2)} sec
          </span>
        </li>
        <li className="flex justify-between">
          <span>Avg Masking Time:</span>
          <span className="font-medium">
            {avgTimes.masking.toFixed(2)} sec
          </span>
        </li>
        <li className="flex justify-between">
          <span>Avg Output Generation Time:</span>
          <span className="font-medium">
            {avgTimes.output.toFixed(2)} sec
          </span>
        </li>
      </ul>
      <hr className="mt-3 mb-3 bg-gray-200 text-gray-200" />
      <div className="flex items-center justify-center">
        <LineChart
          avgTimes={avgTimes}
        />
      </div>
    </div>
  );
};

export default ProcessingDetailsCard;