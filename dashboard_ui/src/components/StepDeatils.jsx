const StepDeatils = () => {
  return (
    <>
      <div className="absolute top-[5%] right-[45%] bg-white text-black p-4 rounded-lg shadow-lg w-80">
        <div className="flex justify-between mb-2">
          <span className="bg-green-200 text-green-800 text-sm px-2 py-1 rounded">
            Download
          </span>
        </div>
        <h3 className="font-bold">Download Stage</h3>
        <p className="text-gray-700 text-sm">
          Download source files from Omnidocs
        </p>
      </div>

      <div className="absolute top-[32%] right-[10%] bg-white text-black p-4 rounded-lg shadow-lg w-80">
        <div className="flex justify-between mb-2">
          <span className="bg-blue-200 text-blue-800 text-sm px-2 py-1 rounded">
            Extraction
          </span>
        </div>
        <h3 className="font-bold">Extract Stage</h3>
        <p className="text-gray-700 text-sm">
          Extract valid files for processing
        </p>
      </div>

      <div className="absolute top-[55%] right-[45%] bg-white text-black p-4 rounded-lg shadow-lg w-80">
        <div className="flex justify-between mb-2">
          <span className="bg-yellow-200 text-yellow-800 text-sm px-2 py-1 rounded">
            Identification & Masking
          </span>
        </div>
        <h3 className="font-bold">Yolo, LayoutLM, Paddle</h3>
        <p className="text-gray-700 text-sm">
          Identify and mask files intelligently
        </p>
      </div>

      <div className="absolute bottom-[4%] right-[10%] bg-white text-black p-4 rounded-lg shadow-lg w-80">
        <div className="flex justify-between mb-2">
          <span className="bg-purple-200 text-purple-800 text-sm px-2 py-1 rounded">
            Upload
          </span>
        </div>
        <h3 className="font-bold">Final upload to Omnidocs</h3>
        <p className="text-gray-700 text-sm">Upload final files to Omnidocs</p>
      </div>
    </>
  );
};

export default StepDeatils;
