"use client"

import { useState, useEffect, useRef } from "react"
import { ChevronDown, Cpu, HardDrive, Activity } from "lucide-react"
import JointCards from "../components/JointCards"
import {
  fetchProcessNames,
  fetchProcessLiveness,
  fetchCpuUtilization,
  fetchMemoryUtilization,
} from "../api/APICalling"

const HealthCheckup = () => {
  const [isProcessDropdownOpen, setIsProcessDropdownOpen] = useState(false)
  const [selectedProcess, setSelectedProcess] = useState("All Processes")
  const [allProcessData, setAllProcessData] = useState({})
  const [processData, setProcessData] = useState([])
  const [cpuPercentage, setCpuPercentage] = useState(0)
  const [memoryPercentage, setMemoryPercentage] = useState(0)
  const dropdownRef = useRef(null)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const names = await fetchProcessNames()
        const liveness = await fetchProcessLiveness()
        const cpu = await fetchCpuUtilization()
        const memory = await fetchMemoryUtilization()

        const structuredData = {}
        names.forEach((name) => {
          structuredData[name] = liveness.filter((proc) => proc.name === name)
        })

        setAllProcessData(structuredData)
        setProcessData(Object.values(structuredData).flat())
        setCpuPercentage(cpu)
        setMemoryPercentage(memory)
      } catch (err) {
        console.error("Error fetching data:", err)
      }
    }

    fetchData()
  }, [])

  const stats = {
    processLiveness: processData?.length ?? 0,
    memoryUtilization: memoryPercentage ? `${memoryPercentage}%` : "Loading...",
    cpuUtilization: cpuPercentage ? `${cpuPercentage}%` : "Loading...",
  }

  const processes = ["All Processes", ...Object.keys(allProcessData)]

  const handleProcessSelect = (process) => {
    setSelectedProcess(process)
    setProcessData(
      process === "All Processes" ? Object.values(allProcessData).flat() : allProcessData[process] || []
    )
    setIsProcessDropdownOpen(false)
  }

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsProcessDropdownOpen(false)
      }
    }
    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  const StatusBadge = ({ status }) => {
    const getStatusStyles = (status) => {
      switch (status) {
        case "Running": return "text-green-700"
        case "IDLE": return "text-xs font-medium text-red-500"
        default: return "bg-gray-100 text-gray-700 border border-gray-300"
      }
    }
    return <span className={`px-2 py-1 text-xs font-medium rounded-md ${getStatusStyles(status)}`}>{status}</span>
  }

  const CircularProgress = ({ percentage, size = 80, strokeWidth = 6, color = "red" }) => {
    const radius = (size - strokeWidth) / 2
    const circumference = radius * 2 * Math.PI
    const strokeDasharray = `${(percentage / 100) * circumference} ${circumference}`
    return (
      <div className="relative" style={{ width: size, height: size }}>
        <svg className="transform -rotate-90" width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          <circle cx={size / 2} cy={size / 2} r={radius} stroke="#E5E7EB" strokeWidth={strokeWidth} fill="none" />
          <circle cx={size / 2} cy={size / 2} r={radius} stroke={color} strokeWidth={strokeWidth} fill="none" strokeDasharray={strokeDasharray} strokeLinecap="round" />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center text-sm font-bold text-gray-900">
          {percentage}%
        </div>
      </div>
    )
  }

 const MemoryVisualization = () => {
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const used = parseFloat(memoryPercentage) || 0;
  const free = Math.max(0, (100 - used).toFixed(1));
  const progress = (used / 100) * circumference;

  return (
    <div className="bg-white rounded-1xl border border-gray-300 p-4 h-44 w-full flex flex-col justify-between shadow-sm">
      <div className="flex items-center mb-2">
        <HardDrive className="w-5 h-5 text-green-600 mr-2" />
        <span className="font-medium text-gray-900">Memory Utilization</span>
      </div>
      <div className="ml-25 flex flex-1 items-center justify-between">
        <div className="relative mr-4 w-20 h-20 flex items-center justify-center">
          <svg viewBox="0 0 80 80" className="w-full h-full transform -rotate-90">
            <circle cx="40" cy="40" r={radius} stroke="#E5E7EB" strokeWidth="6" fill="none" />
            <circle
              cx="40"
              cy="40"
              r={radius}
              stroke="red"
              strokeWidth="6"
              fill="none"
              strokeDasharray={`${progress} ${circumference}`}
              strokeLinecap="round"
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
            <div className="text-sm font-semibold text-gray-900">{used}%</div>
            <div className="text-xs text-gray-500">Used</div>
          </div>
        </div>
        <div className="space-y-2">
          <div className="flex items-center text-sm text-gray-700">
            <div className="w-2.5 h-2.5 bg-red-600 rounded-full mr-2" />
            Used: {used}%
          </div>
          <div className="flex items-center text-sm text-gray-700">
            <div className="w-2.5 h-2.5 bg-gray-300 rounded-full mr-2" />
            Free: {free}%
          </div>
        </div>
      </div>
    </div>
  );
};


const CPUVisualization = () => {
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const used = parseFloat(cpuPercentage) || 0;
  const free = Math.max(0, (100 - used).toFixed(1));
  const progress = (used / 100) * circumference;

  return (
    <div className="bg-white rounded-1xl border border-gray-300 p-4 h-44 w-full flex flex-col justify-between shadow-sm">
      <div className="flex items-center mb-2">
        <Cpu className="w-5 h-5 text-blue-600 mr-2" />
        <span className="font-medium text-gray-900">CPU Utilization</span>
      </div>
      <div className="ml-25 flex flex-1 items-center justify-between">
        <div className="relative mr-4 w-20 h-20 flex items-center justify-center">
          <svg viewBox="0 0 80 80" className="w-full h-full transform -rotate-90">
            <circle cx="40" cy="40" r={radius} stroke="#E5E7EB" strokeWidth="6" fill="none" />
            <circle
              cx="40"
              cy="40"
              r={radius}
              stroke="#FF0000" // Blue color for CPU
              strokeWidth="6"
              fill="none"
              strokeDasharray={`${progress} ${circumference}`}
              strokeLinecap="round"
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
            <div className="text-sm font-semibold text-gray-900">{used}%</div>
            <div className="text-xs text-gray-500">Used</div>
          </div>
        </div>
        <div className="space-y-2">
          <div className="flex items-center text-sm text-gray-700">
            <div className="w-2.5 h-2.5 bg-red-600 rounded-full mr-2" />
            Used: {used}%
          </div>
          <div className="flex items-center text-sm text-gray-700">
            <div className="w-2.5 h-2.5 bg-gray-300 rounded-full mr-2" />
            Free: {free}%
          </div>
        </div>
      </div>
    </div>
  );
};


return (
  <div className="min-h-screen">
    <div className="mx-auto">
      <h1 className="text-xl font-bold text-gray-900 mb-4">Health Checkup Dashboard</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3 mb-4">
        <div className="flex flex-col gap-2">
          <JointCards stats={stats} />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <MemoryVisualization />
          <CPUVisualization />
        </div>
      </div>

      <div className="bg-white rounded-md border border-gray-300 p-3 text-sm">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center">
            <Activity className="ml-2 w-5 h-5 text-red-600 mr-1" />
            <h2 className="ml-5 font-semibold text-gray-900">Process Liveness</h2>
          </div>
          <div className="flex items-center space-x-3">
            <div className="relative" ref={dropdownRef}>
              <button
                onClick={() => setIsProcessDropdownOpen(!isProcessDropdownOpen)}
                className="flex items-center justify-between px-2.5 py-1.5 text-sm bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 min-w-[120px]"
              >
                {selectedProcess}
                <ChevronDown className="w-4 h-4 ml-2" />
              </button>
              {isProcessDropdownOpen && (
                <div className="absolute right-0 z-50 w-31 mt-1 bg-white border border-gray-300 rounded-md shadow-lg">
                  {processes.map((process) => (
                    <button
                      key={process}
                      onClick={() => handleProcessSelect(process)}
                      className="w-full px-3 py-2 text-sm text-left hover:bg-gray-50 focus:outline-none"
                    >
                      {process}
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="overflow-hidden border border-gray-100 rounded-lg">
          <table className="w-full table-fixed divide-y divide-gray-100">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-13 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Process</th>
                <th className="px-1 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Description</th>
                <th className="px-27 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                <th className="px-15 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {processData.map((item, index) => (
                <tr key={index} className="hover:bg-gray-50">
                  <td className="px-13 py-2 whitespace-nowrap text-sm font-medium text-gray-900">{item.name}</td>
                  <td className="px-1 py-2 text-sm text-gray-500 max-w-md">{item.description}</td>
                  <td className="px-25 py-2 whitespace-nowrap">
                    <StatusBadge status={item.status} />
                  </td>
                  <td className="pl-4 py-2 whitespace-nowrap text-sm text-gray-500">
                    <div className="flex items-center space-x-2 ml-10">
                      <button className="px-4 py-1 text-xs font-medium text-green-500 border border-green-500 rounded transition">Start</button>
                      <button className="px-4 py-1 text-xs font-medium text-red-500 border border-red-500 rounded transition">Stop</button>
                      <button className="px-4 py-1 text-xs font-medium text-yellow-500 border border-yellow-500 rounded transition">Restart</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
);

}

export default HealthCheckup
