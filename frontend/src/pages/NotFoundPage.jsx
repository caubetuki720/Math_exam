import { Result, Button } from "antd";
import { Link } from "react-router-dom";

function NotFoundPage() {
  return (
    <Result
      status="404"
      title="404"
      subTitle="Trang bạn đang tìm không tồn tại."
      extra={
        <Button type="primary">
          <Link to="/">Quay về trang chủ</Link>
        </Button>
      }
    />
  );
}

export default NotFoundPage;
