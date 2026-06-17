const LineConnection = () => {
  return (
    <>
      <div className="absolute top-[20%] left-[40%] w-40 h-40">
        <svg width="100%" height="100%" viewBox="0 0 160 160" fill="none">
          <line
            x1="0"
            y1="1"
            x2="150"
            y2="1"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            className="animate-dash"
          />
          <line
            x1="159"
            y1="10"
            x2="159"
            y2="160"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            className="animate-dash"
          />
          <path
            d="M150 1 Q159 1 159 10"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            fill="none"
            className="animate-dash"
          />
        </svg>
      </div>

      <div className="absolute w-40 h-40 top-[40%] left-[30%]">
        {" "}
        <svg width="100%" height="100%" viewBox="0 0 160 160" fill="none">
          <line
            x1="10"
            y1="1"
            x2="160"
            y2="1"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            className="animate-dash-left"
          />
          <line
            x1="1"
            y1="10"
            x2="1"
            y2="160"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            className="animate-dash"
          />
          <path
            d="M10 1 Q1 1 1 10"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            fill="none"
            className="animate-dash"
          />
        </svg>
      </div>
      <div className="absolute w-40 h-40 top-[65%] left-[40%]">
        <svg width="100%" height="100%" viewBox="0 0 160 160" fill="none">
          <line
            x1="0"
            y1="1"
            x2="150"
            y2="1"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            className="animate-dash"
          />
          <line
            x1="159"
            y1="10"
            x2="159"
            y2="160"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            className="animate-dash"
          />
          <path
            d="M150 1 Q159 1 159 10"
            stroke="#ffffff"
            strokeWidth="2"
            strokeDasharray="6 2"
            fill="none"
            className="animate-dash"
          />
        </svg>
      </div>
    </>
  );
};

export default LineConnection;
