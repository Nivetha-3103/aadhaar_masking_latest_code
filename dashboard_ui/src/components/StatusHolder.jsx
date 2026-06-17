import { useState } from "react";
import { Radio } from "antd";

const StatusHolder = () => {
  const [selectedOption, setSelectedOption] = useState("all");

  return (
    <div className="hidden md:block">
      <Radio.Group
        size="small"
        value={selectedOption}
        onChange={(e) => setSelectedOption(e.target.value)}
        optionType="button"
        buttonStyle="solid"
      >
        <Radio.Button value="all">All</Radio.Button>
        <Radio.Button value="claim">Claim Number</Radio.Button>
        <Radio.Button value="proposal">Proposal Number</Radio.Button>
        <Radio.Button value="policy">Policy Number</Radio.Button>
        <Radio.Button value="others">Others</Radio.Button>
      </Radio.Group>
    </div>
  );
};

export default StatusHolder;
