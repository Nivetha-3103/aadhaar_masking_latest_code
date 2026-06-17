import { useState, useEffect, useRef } from "react";
import Logo from "../assets/images/logo/logo.png";
import { SPLASH_SCREEN, SPLASH_RANGE } from "../utils/Config";
import SplashScreen from "../components/SplashScreen";
import { useNavigate } from "react-router-dom";
import useAuth from "../hooks/useAuth";

const MessageBox = ({ message, type }) => {
  if (!message) return null;

  const bgColor = type === "error" ? "bg-red-100" : "bg-green-100";
  const textColor = type === "error" ? "text-red-700" : "text-green-700";
  const borderColor = type === "error" ? "border-red-400" : "border-green-400";

  return (
    <div
      className={`fixed top-5 left-5 p-3 rounded-lg shadow-lg ${bgColor} ${textColor} border-l-4 ${borderColor} z-50 transition-all duration-300 ease-in-out transform`}
    >
      <div className="flex items-center justify-between">
        <p className="font-medium text-xs sm:text-sm">{message}</p>
      </div>
    </div>
  );
};

const Login = () => {
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState(new Array(6).fill(""));
  const [showOtpField, setShowOtpField] = useState(false);
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [resendOtpTimer, setResendOtpTimer] = useState(0);
  const [loading, setLoading] = useState(SPLASH_SCREEN);
  const otpInputRefs = useRef([]);
  const navigate = useNavigate();
  const { login } = useAuth();

  useEffect(() => {
    if (SPLASH_SCREEN) {
      const timer = setTimeout(() => {
        setLoading(false);
      }, SPLASH_RANGE * 1000);
      return () => clearTimeout(timer);
    }
  }, []);

  const validateEmail = (email) => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const validateOtp = (otpArray) => {
    const fullOtp = otpArray.join("");
    const otpRegex = /^\d{6}$/;
    return otpRegex.test(fullOtp);
  };

  const handleGetOtp = () => {
    if (!validateEmail(email)) {
      setMessage("Please enter a valid email address.");
      setMessageType("error");
      return;
    }

    setIsLoading(true);
    setMessage("Sending OTP");
    setMessageType("success");

    setTimeout(() => {
      setIsLoading(false);
      setShowOtpField(true);
      setMessage(`OTP sent in SMS. Please check your inbox.`);
      setMessageType("success");
      setResendOtpTimer(60);
      if (otpInputRefs.current[0]) {
        otpInputRefs.current[0].focus();
      }
    }, 2000);
  };

  const handleResendOtp = () => {
    if (!validateEmail(email)) {
      setMessage("Please enter a valid email address to resend OTP.");
      setMessageType("error");
      return;
    }

    setIsLoading(true);
    setMessage("Resending OTP");
    setMessageType("success");
    setOtp(new Array(6).fill(""));

    setTimeout(() => {
      setIsLoading(false);
      setMessage(`OTP re-sent to ${email}.`);
      setMessageType("success");
      setResendOtpTimer(60);
      if (otpInputRefs.current[0]) {
        otpInputRefs.current[0].focus();
      }
    }, 2000);
  };

  const handleVerifyOtp = () => {
    const fullOtp = otp.join("");

    if (email !== "sa@bsli.com") {
      setMessage("Access denied. This email is not allowed.");
      setMessageType("error");
      return;
    }

    if (!validateOtp(otp)) {
      setMessage("Please enter a valid 6-digit OTP.");
      setMessageType("error");
      return;
    }

    const now = new Date();
    const day = String(now.getDate()).padStart(2, "0");
    const month = String(now.getMonth() + 1).padStart(2, "0");
    const year = String(now.getFullYear()).slice(-2);
    const currentOtp = `${day}${month}${year}`;

    setIsLoading(true);
    setMessage("Verifying OTP");
    setMessageType("success");

    setTimeout(() => {
      setIsLoading(false);
      if (fullOtp === currentOtp) {
        setMessage("Login successful! Redirecting to Dashboard");
        setMessageType("success");
        login(email);
        setTimeout(() => {
          navigate("/dashboard");
        }, 1500);
      } else {
        setMessage("Invalid OTP. Please try again.");
        setMessageType("error");
      }
    }, 2000);
  };

  const closeMessage = () => {
    setMessage("");
    setMessageType("");
  };

  useEffect(() => {
    let timer;
    if (message) {
      timer = setTimeout(() => {
        closeMessage();
      }, 5000);
    }
    return () => clearTimeout(timer);
  }, [message]);

  useEffect(() => {
    let countdown;
    if (resendOtpTimer > 0 && showOtpField) {
      countdown = setTimeout(() => {
        setResendOtpTimer((prev) => prev - 1);
      }, 1000);
    }
    return () => clearTimeout(countdown);
  }, [resendOtpTimer, showOtpField]);

  const handleOtpChange = (e, index) => {
    const { value } = e.target;
    if (isNaN(value) || value.length > 1) {
      return;
    }

    const newOtp = [...otp];
    newOtp[index] = value;
    setOtp(newOtp);

    if (value && index < 5 && otpInputRefs.current[index + 1]) {
      otpInputRefs.current[index + 1].focus();
    }
  };

  const handleOtpKeyDown = (e, index) => {
    if (
      e.key === "Backspace" &&
      !otp[index] &&
      index > 0 &&
      otpInputRefs.current[index - 1]
    ) {
      otpInputRefs.current[index - 1].focus();
    }
    if (
      e.key === "ArrowRight" &&
      index < 5 &&
      otpInputRefs.current[index + 1]
    ) {
      otpInputRefs.current[index + 1].focus();
    }
    if (e.key === "ArrowLeft" && index > 0 && otpInputRefs.current[index - 1]) {
      otpInputRefs.current[index - 1].focus();
    }
  };

  const isEmailButtonDisabled = !validateEmail(email) || isLoading;
  const isOtpButtonDisabled = !validateOtp(otp) || isLoading;

  return (
    <>
      {loading ? (
        <SplashScreen />
      ) : (
        <>
          <div className="background-container">
            <MessageBox
              message={message}
              type={messageType}
              onClose={closeMessage}
            />

            <header className="w-full max-w-md bg-red-700 text-white p-3 rounded-t-lg shadow-md text-center">
              <h1 className="text-lg sm:text-xl font-bold">
                Cyberark Secure Login
              </h1>
            </header>

            <div className="bg-white p-5 sm:p-7 md:p-7 rounded-b-2xl shadow-xl w-full max-w-md border border-red-200 transform transition-all duration-300 flex-grow">
              <div className="flex flex-row items-center justify-center mb-2">
                <img src={Logo} className="w-30 h-14" alt="Company Logo" />{" "}
              </div>
              <h2 className="text-lg font-bold text-center text-red-700 mt-5 mb-5 sm:mb-7">
                Aadhaar Masking Dashboard
              </h2>
              <h2 className="text-md font-bold text-center text-gray-700 mb-5 sm:mb-7">
                Login to Continue
              </h2>

              <div
                className="transition-opacity duration-500 ease-in-out"
                key={showOtpField ? "otp-view" : "email-view"}
              >
                {!showOtpField ? (
                  <div className="space-y-3">
                    <label
                      htmlFor="email"
                      className="block text-xs font-medium text-gray-700"
                    >
                      Email Address
                    </label>
                    <input
                      type="email"
                      id="email"
                      autoComplete="off"
                      className={`mt-1 block w-full px-3 py-1.5 border ${
                        validateEmail(email) || email === ""
                          ? "border-gray-300"
                          : "border-red-500"
                      } rounded-md shadow-sm focus:outline-none focus:ring focus:ring-red-500 focus:border-red-500 text-sm transition-colors duration-200`}
                      placeholder="sa@bsli.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      aria-label="Email address input"
                    />
                    <button
                      onClick={handleGetOtp}
                      disabled={isEmailButtonDisabled}
                      className={`w-full py-1.5 px-3 rounded-md text-white font-semibold shadow-sm transition-all duration-300 ease-in-out text-sm
                  ${
                    isEmailButtonDisabled
                      ? "bg-red-300 cursor-not-allowed"
                      : "bg-red-600 hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 hover:shadow-md hover:cursor-pointer"
                  }
                `}
                      aria-label="Get OTP button"
                    >
                      {isLoading ? (
                        <div className="flex items-center justify-center">
                          <svg
                            className="animate-spin h-4 w-4 text-white mr-2"
                            viewBox="0 0 24 24"
                          >
                            <circle
                              className="opacity-25"
                              cx="12"
                              cy="12"
                              r="10"
                              stroke="currentColor"
                              strokeWidth="4"
                            ></circle>
                            <path
                              className="opacity-75"
                              fill="currentColor"
                              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                            ></path>
                          </svg>
                          Processing
                        </div>
                      ) : (
                        "Get OTP"
                      )}
                    </button>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <label
                      htmlFor="otp"
                      className="block text-xs font-medium text-gray-700 text-center"
                    >
                      Enter 6-digit OTP
                    </label>
                    <div className="flex justify-center space-x-1.5 sm:space-x-2 mt-1">
                      {otp.map((digit, index) => (
                        <input
                          key={index}
                          type="text"
                          maxLength="1"
                          value={digit}
                          onChange={(e) => handleOtpChange(e, index)}
                          onKeyDown={(e) => handleOtpKeyDown(e, index)}
                          ref={(el) => (otpInputRefs.current[index] = el)}
                          className={`w-9 h-11 sm:w-10 sm:h-12 text-xl sm:text-2xl text-center border ${
                            digit === "" ? "border-gray-300" : "border-red-500"
                          } rounded-md shadow-sm focus:outline-none focus:ring-red-500 focus:border-red-500 transition-colors duration-200`}
                          aria-label={`OTP digit ${index + 1}`}
                        />
                      ))}
                    </div>
                    <button
                      onClick={handleVerifyOtp}
                      disabled={isOtpButtonDisabled}
                      className={`w-full py-1.5 px-3 rounded-md text-white font-semibold shadow-sm transition-all duration-300 ease-in-out mt-3
                  ${
                    isOtpButtonDisabled
                      ? "bg-red-300 cursor-not-allowed"
                      : "bg-red-600 hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2 hover:shadow-md hover:cursor-pointer"
                  }
                `}
                      aria-label="Verify OTP button"
                    >
                      {isLoading ? (
                        <div className="flex items-center justify-center">
                          <svg
                            className="animate-spin h-4 w-4 text-white mr-2"
                            viewBox="0 0 24 24"
                          >
                            <circle
                              className="opacity-25"
                              cx="12"
                              cy="12"
                              r="10"
                              stroke="currentColor"
                              strokeWidth="4"
                            ></circle>
                            <path
                              className="opacity-75"
                              fill="currentColor"
                              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                            ></path>
                          </svg>
                          Verifying
                        </div>
                      ) : (
                        "Verify OTP"
                      )}
                    </button>

                    <div className="flex justify-between items-center mt-3 text-xs">
                      <button
                        onClick={() => {
                          setShowOtpField(false);
                          setEmail("");
                          setOtp(new Array(6).fill(""));
                          setResendOtpTimer(0);
                        }}
                        className="text-red-500 hover:text-red-700 transition-colors duration-200 font-semibold hover:cursor-pointer"
                        aria-label="Go back to email input"
                      >
                        Go back
                      </button>
                      <button
                        onClick={handleResendOtp}
                        disabled={resendOtpTimer > 0 || isLoading}
                        className={`text-red-500 hover:text-red-700 transition-colors duration-200 font-semibold hover:cursor-pointer
                    ${
                      resendOtpTimer > 0 || isLoading
                        ? "cursor-not-allowed opacity-50"
                        : ""
                    }
                  `}
                        aria-label="Resend OTP button"
                      >
                        {resendOtpTimer > 0
                          ? `Resend OTP (${resendOtpTimer}s)`
                          : "Resend OTP"}
                      </button>
                    </div>
                  </div>
                )}
                <div className="mt-5 text-xs text-center text-gray-500">
                  <p>
                    <span className="text-red-700 font-semibold">Note:</span>{" "}
                    OTP for sa@bsli.com is today’s date DDMMYY
                  </p>
                </div>
              </div>
            </div>

            <footer className="w-full max-w-md bg-red-700 text-white p-2 rounded-b-lg shadow-md text-center mt-4">
              <p className="text-xs sm:text-sm">
                &copy; {new Date().getFullYear()} ABHI. All rights reserved.
              </p>
            </footer>
          </div>
        </>
      )}
    </>
  );
};

export default Login;
