import { DatePicker } from "antd";
import dayjs from "dayjs";

const { RangePicker } = DatePicker;

const DateRanger = ({ DATE_INTERVAL = 1 }) => {
  const yesterday = dayjs().subtract(DATE_INTERVAL, "day");

  return (
    <div>
      <RangePicker
        defaultValue={[yesterday, yesterday]}
        format="YYYY-MM-DD"
        size="small"
      />
    </div>
  );
};

export default DateRanger;
