import { useCallback, useEffect, useState } from "react";
import { Button, Card, Descriptions, Empty, Space, Spin, Table, Tag, Typography, message } from "antd";
import { ArrowLeftOutlined, ReloadOutlined } from "@ant-design/icons";
import { useNavigate, useParams } from "react-router-dom";
import api from "../services/api";

const { Title, Text } = Typography;
const getError = (error) => error?.response?.data?.detail || error?.message || "Không thể tải dữ liệu";

export default function ClassDetailPage() {
  const { classId } = useParams();
  const navigate = useNavigate();
  const [classInfo, setClassInfo] = useState(null);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [classResponse, memberResponse] = await Promise.all([
        api.get(`/classes/${classId}`),
        api.get(`/class-members/?class_id=${encodeURIComponent(classId)}`),
      ]);
      setClassInfo(classResponse.data?.data || null);
      setMembers(Array.isArray(memberResponse.data?.data) ? memberResponse.data.data : []);
    } catch (error) {
      message.error(getError(error));
      setClassInfo(null);
    } finally {
      setLoading(false);
    }
  }, [classId]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const columns = [
    { title: "Học sinh", dataIndex: "student_name", key: "student_name" },
    { title: "Email", dataIndex: "email", key: "email", render: (v) => v || "—" },
    { title: "Mã tài khoản", dataIndex: "user_id", key: "user_id" },
    { title: "Ngày tham gia", dataIndex: "joined_at", key: "joined_at", render: (v) => v ? new Date(v).toLocaleString("vi-VN") : "—" },
  ];

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate("/classes")}>Quay lại</Button>
        <Button icon={<ReloadOutlined />} onClick={load}>Tải lại</Button>
      </Space>
      {loading ? <div style={{ padding: 48, textAlign: "center" }}><Spin size="large" /></div> : !classInfo ? (
        <Card><Empty description="Không tìm thấy lớp học" /></Card>
      ) : (
        <>
          <div style={{ marginBottom: 20 }}>
            <Title level={2}>{classInfo.name}</Title>
            <Text type="secondary">Thông tin lớp học và danh sách thành viên thực tế.</Text>
          </div>
          <Card title="Thông tin lớp học" style={{ marginBottom: 16 }}>
            <Descriptions column={{ xs: 1, sm: 2 }}>
              <Descriptions.Item label="Tên lớp">{classInfo.name}</Descriptions.Item>
              <Descriptions.Item label="Mã lớp">{classInfo.id}</Descriptions.Item>
              <Descriptions.Item label="Mô tả" span={2}>{classInfo.description || "Chưa có mô tả"}</Descriptions.Item>
              <Descriptions.Item label="Sĩ số"><Tag color="blue">{members.length} học sinh</Tag></Descriptions.Item>
            </Descriptions>
          </Card>
          <Card title="Danh sách học sinh">
            <Table rowKey={(row) => row.id || row.user_id} columns={columns} dataSource={members}
              pagination={{ pageSize: 10 }} scroll={{ x: 750 }}
              locale={{ emptyText: "Lớp chưa có học sinh" }} />
          </Card>
        </>
      )}
    </div>
  );
}
