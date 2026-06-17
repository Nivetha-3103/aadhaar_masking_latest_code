import { Modal } from "antd";

const ConfirmLogoutModal = ({ visible, onConfirm, onCancel }) => {
  return (
    <Modal
      open={visible}
      title="Confirm Logout"
      onOk={onConfirm}
      onCancel={onCancel}
      okText="Logout"
      cancelText="Cancel"
      centered
      closable={false}
      width={300}
    >
      <p>Are you sure you want to logout?</p>
    </Modal>
  );
};

export default ConfirmLogoutModal;
