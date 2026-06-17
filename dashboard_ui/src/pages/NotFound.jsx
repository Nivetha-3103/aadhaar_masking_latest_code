import { Link } from "react-router-dom";
import "../styles/NotFound.css";

const NotFound = () => {
  return (
    <section className="page_404">
      <div className="container404">
        <div className="row">
          <div className="col-sm-12 text-center">
            <div className="four_zero_four_bg">
              <h1 className="text-center"></h1>
            </div>

            <div className="contant_box_404">
              <h3 className="h2">Page Not Found</h3>
              <p>The page you are looking for is not available!</p>
              <Link to="/" className="link_404">
                Go to Home
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default NotFound;
