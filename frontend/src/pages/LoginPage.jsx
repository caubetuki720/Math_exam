
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  Card,
  Form,
  Input,
  Button,
  Typography,
  message,
} from "antd";

import { useAuth } from "../contexts/AuthContext";

const { Title, Text } = Typography;

function LoginPage() {
  const navigate = useNavigate();
  const { login, user, loading, isAuthenticated } = useAuth();

  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && isAuthenticated && user) {
      navigate("/", { replace: true });
    }
  }, [loading, isAuthenticated, user, navigate]);

  const handleSubmit = async (values) => {
    try {
      setSubmitting(true);

      await login(values.email, values.password);

      message.success("Đăng nhập thành công!");
      navigate("/", { replace: true });
    } catch (error) {
      const detail = error.response?.data?.detail;

      message.error(
        typeof detail === "string"
          ? detail
          : error.message || "Đăng nhập thất bại!"
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-container">
      <Card className="login-card">
        <Title level={3}>Đăng nhập</Title>

        <Text type="secondary">
          Hệ thống Math Exercise AI
        </Text>

        <Form
          layout="vertical"
          onFinish={handleSubmit}
          style={{ marginTop: 24 }}
          autoComplete="on"
        >
          <Form.Item
            label="Email"
            name="email"
            rules={[
              {
                required: true,
                message: "Vui lòng nhập email!",
              },
              {
                type: "email",
                message: "Email không hợp lệ!",
              },
            ]}
          >
            <Input
              placeholder="Nhập email"
              autoComplete="username"
            />
          </Form.Item>

          <Form.Item
            label="Mật khẩu"
            name="password"
            rules={[
              {
                required: true,
                message: "Vui lòng nhập mật khẩu!",
              },
            ]}
          >
            <Input.Password
              placeholder="Nhập mật khẩu"
              autoComplete="current-password"
            />
          </Form.Item>

          <Button
            type="primary"
            htmlType="submit"
            block
            loading={submitting}
            disabled={loading}
          >
            Đăng nhập
          </Button>
        </Form>
      </Card>
    </div>
  );
}

export default LoginPage;
