import Logo from "../assets/images/logo/logo.png";

const SplashScreen = () => {
  return (
    <div className="flex flex-col items-center justify-center h-screen bg-white">
      <img src={Logo} alt="Logo" className="w-32 animate-pulse" />
      {/* <br />
      <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-red-700"></div> */}
    </div>
  );
};

export default SplashScreen;
