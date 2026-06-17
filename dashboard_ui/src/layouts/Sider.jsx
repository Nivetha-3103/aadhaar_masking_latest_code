import { useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Settings,
  Workflow,
  CalendarDays,
  FolderClosed,
  Power,
  UserRoundCheck,
  Replace,
  Plus,
} from "lucide-react";
import menuData from "../assets/menuicons/menuicons.json";
import { Tooltip } from "antd";
import ConfirmLogoutModal from "../components/ConfirmLogoutModal";
import { useEffect, useState } from "react";
import SelectProcessModal from "../components/SelectProcessModal";
import useAuth from "../hooks/useAuth";

const iconMap = {
  LayoutDashboard,
  Workflow,
  Settings,
  FolderClosed,
  CalendarDays,
};

function Sider() {
  const [natificationCount, setNotificationCount] = useState(0);
  const [modalVisible, setModalVisible] = useState(false);
  const [modalVisibleProcess, setModalVisibleProcess] = useState(false);
  const name = "ABHIL Dashboard";
  const location = useLocation();
  const navigate = useNavigate();
  const { logout } = useAuth();
  const [username, setUsername] = useState("");

  useEffect(() => {
    const storedName = localStorage.getItem("userName");
    if (storedName) {
      setUsername(storedName);
    }
  }, []);

  const handleLogout = () => {
    logout();
    setModalVisible(false);
    navigate("/login");
  };

  const handleSelectProcess = (selected) => {
    setModalVisibleProcess(false);
  };

  return (
    <>
      <div
        className={`bg-neutral-100 h-screen fixed left-0 top-0 w-14 transition-[width] duration-500 ease-in-out flex flex-col p-3`}
      >
        <div className="flex items-center justify-center h-8 w-full mt-2">
          <span className="bg-black text-white font-bold rounded-br-lg rounded-tl-lg flex items-center justify-center text-sm w-6 h-6">
            {name.charAt(0)}
          </span>
        </div>

        <div className="mt-8 space-y-4 w-full flex-grow">
          {menuData.menuicons.map((item, index) => {
            const IconComponent = iconMap[item.icon];
            const isActive = location.pathname === item.to;

            return (
              <div
                key={index}
                onClick={() => navigate(item.to)}
                className={`flex items-center w-full relative cursor-pointer group ${
                  isActive ? "rounded-md" : ""
                }`}
              >
                <div className="ml-2 flex justify-center items-center absolute left-0 top-1/2 -translate-y-1/2">
                  <Tooltip title={item.subtitle} placement="right">
                    <IconComponent
                      className={`w-5 h-5 ${
                        isActive
                          ? "text-red-800"
                          : "text-gray-500 group-hover:text-red-700"
                      }`}
                    />
                  </Tooltip>
                </div>
                <div
                  className={`ml-10 transition-all duration-300 overflow-hidden`}
                >
                  <span className="text-sm truncate">{item.name}</span>
                </div>
              </div>
            );
          })}
        </div>

        <div className="mt-4">
          <div
            onClick={() => navigate("/settings")}
            className={`flex items-center w-full relative cursor-pointer group ${
              location.pathname === "/settings" ? "rounded-md" : ""
            }`}
          >
            <div className="ml-2 flex justify-center items-center absolute left-0 top-1/2 -translate-y-1/2">
              <Tooltip title="Health" placement="right">
                <div className="relative inline-block">
                  <Settings
                    className={`w-5 h-5 ${
                      location.pathname === "/settings"
                        ? "text-red-800"
                        : "text-gray-500 group-hover:text-red-700"
                    }`}
                  />
                  <span className="absolute -top-3 -right-3 text-red-700 text-xs rounded-full w-5 h-5 flex items-center justify-center">
                    {natificationCount > 5 ? (
                      <span className="flex flex-row items-center ml-1">
                        5
                        <Plus size={9} />
                      </span>
                    ) : (
                      natificationCount
                    )}
                  </span>
                </div>
              </Tooltip>
            </div>
            <div className="ml-10 transition-all duration-300 overflow-hidden">
              <span className="text-sm truncate">Settings</span>
            </div>
          </div>
        </div>
        <div className="mt-4">
          <div className={`flex items-center w-full relative cursor-pointer`}>
            <div className="ml-2 flex justify-center items-center absolute left-0 top-1/2 -translate-y-1/2">
              <Tooltip title="Switch Process" placement="right">
                <Replace
                  className={`w-5 h-5 text-gray-500 hover:text-red-700 hover:cursor-pointer`}
                  onClick={() => setModalVisibleProcess(true)}
                />
              </Tooltip>
            </div>
            <div className="ml-10 transition-all duration-300 overflow-hidden">
              <span className="text-sm truncate">Settings</span>
            </div>
          </div>
        </div>
        <div className="mt-4">
          <div
            className={`flex items-center w-full relative cursor-pointer group`}
          >
            <div className="ml-2 flex justify-center items-center absolute left-0 top-1/2 -translate-y-1/2">
              <Tooltip title={username || "Super Admin"} placement="right">
                <UserRoundCheck className={`w-5 h-6 text-red-800`} />
              </Tooltip>
            </div>
            <div className="ml-10 transition-all duration-300 overflow-hidden">
              <span className="text-sm truncate">Logout</span>
            </div>
          </div>
        </div>
        <div className="mt-4">
          <div className={`flex items-center w-full relative cursor-pointer$`}>
            <div className="ml-2 flex justify-center items-center absolute left-0 top-1/2 -translate-y-1/2">
              <Tooltip title="Logout" placement="right">
                <Power
                  className={`w-5 h-5 text-gray-500 hover:text-red-700 hover:cursor-pointer`}
                  onClick={() => setModalVisible(true)}
                />
              </Tooltip>
            </div>
            <div className="ml-10 transition-all duration-300 overflow-hidden">
              <span className="text-sm truncate">Logout</span>
            </div>
          </div>
        </div>
      </div>
      <ConfirmLogoutModal
        visible={modalVisible}
        onConfirm={handleLogout}
        onCancel={() => setModalVisible(false)}
      />
      <SelectProcessModal
        visible={modalVisibleProcess}
        onConfirm={handleSelectProcess}
        onCancel={() => setModalVisibleProcess(false)}
      />
    </>
  );
}

export default Sider;
