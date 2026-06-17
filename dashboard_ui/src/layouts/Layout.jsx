import Sider from "./Sider";
import logo from "../assets/images/logo/logo.webp";
import SearchBar from "./SearchBar";
import { BellRing, Plus } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useState, useEffect } from "react";

function Layout({ children, title }) {
  const navigate = useNavigate();
  const [natificationCount, setNotificationCount] = useState(0);
  const [loginTime, setLoginTime] = useState("");

  useEffect(() => {
    const storedLoginTime = localStorage.getItem("loginTime");
    if (storedLoginTime) {
      const date = new Date(storedLoginTime);
      const formatted = date
        .toLocaleString("en-US", {
          year: "numeric",
          month: "2-digit",
          day: "2-digit",
          hour: "2-digit",
          minute: "2-digit",
          hour12: true,
        })
        .replace(",", "");

      setLoginTime(formatted);
    }
  }, []);

  return (
    <div className="flex h-screen overflow-hidden">
      <div className="fixed left-0 top-0 h-screen z-20">
        <Sider />
      </div>

      <div className="flex-1 flex flex-col transition-all duration-500 bg-neutral-100 ml-14">
        <div className="bg-white rounded-tl-[15px] p-3 border-l border-t border-gray-300 sticky top-0 z-10 border">
          <div className="flex items-center justify-between">
            <h1 className="text-md text-gray-800 font-medium">{title}</h1>
            <div className="hidden md:block ">
              <div className="flex flex-row items-center justify-between space-x-5">
                <div className="relative inline-block">
                  <BellRing
                    className="text-red-700 hover:scale-105 hover:cursor-pointer mt-1"
                    size={21}
                    onClick={() => navigate("/settings")}
                  />
                  <span className="absolute -top-3 -right-3 text-red-700 text-xs rounded-full w-5 h-5 flex items-center justify-center">
                    {natificationCount > 5 ? (
                      <span className="flex flex-row items-center ml-3">
                        5
                        <Plus size={9} />
                      </span>
                    ) : (
                      natificationCount
                    )}
                  </span>
                </div>
                <SearchBar />
                <img src={logo} className="w-26 h-8" />
              </div>
            </div>
          </div>
        </div>

        <div className="flex-1 bg-white overflow-y-auto p-4 border-l border-gray-300">
          {children}
        </div>

        <div className="fixed bottom-0 right-0 bg-white/80 rounded-tl-sm text-xs text-gray-700 px-3 py-0.5">
          Last Login Time: <span className="font-medium">{loginTime}</span>
        </div>
      </div>
    </div>
  );
}

export default Layout;
