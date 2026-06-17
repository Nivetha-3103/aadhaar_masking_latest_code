import { useState, useEffect } from "react";
import { Modal, Select } from "antd";

const SelectProcessModal = ({
  visible,
  onConfirm,
  onCancel,
  defaultValue = "Production",
}) => {
  const [selected, setSelected] = useState(defaultValue);

  useEffect(() => {
    if (visible) setSelected(defaultValue);
  }, [visible, defaultValue]);

  return (
    <Modal
      open={visible}
      title="Select Process"
      onOk={() => onConfirm(selected)}
      onCancel={onCancel}
      okText="Confirm"
      cancelText="Cancel"
      centered
      width={300}
    >
      <Select
        value={selected}
        onChange={(value) => setSelected(value)}
        className="w-full mt-2"
      >
        <Select.Option value="Production">Production</Select.Option>
        <Select.Option value="Historical">Historical</Select.Option>
      </Select>
    </Modal>
  );
};

export default SelectProcessModal;
