import { useCallback, useEffect, useState } from "react";
import dayjs from "dayjs";
import { Card, Empty, Spin, Table, Tag, Typography, message } from "antd";
import { ReloadOutlined } from "@ant-design/icons";
import { Button, Space } from "antd";
import api from "../services/api";

const { Title, Text } = Typography;

export default function StudentResultsPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get("/results/");
      setRows(Array.isArray(response.data?.data) ? response.data.data : []);
    } catch (error) {
      message.error(error?.response?.data?.detail || error?.message || "Không thể tải kết quả");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const columns = [
    { title: "Bài tập", dataIndex: "assignment_title", key: "assignment" },
    { title: "Đề thi", dataIndex: "exam_title", key: "exam" },
    {
      title: "Điểm", key: "score",
      render: (_, row) => row.total_score === null || row.total_score === undefined
        ? "—"
        : <Text strong>{Number(row.total_score).toFixed(2)}/{row.max_score ?? 10}</Text>,
    },
    {
      title: "Trạng thái", dataIndex: "status", key: "status",
      render: (value) => <Tag color={value === "submitted" ? "success" : value === "expired" ? "warning" : "processing"}>
        {value === "submitted" ? "Đã nộp" : value === "expired" ? "Hết giờ" : value === "in_progress" ? "Đang làm" : "Chưa bắt đầu"}
      </Tag>,
    },
    { title: "Thời gian nộp", dataIndex: "submitted_at", key: "submitted_at", render: (v) => v ? dayjs(v).format("DD/MM/YYYY HH:mm") : "—" },
  ];

  return (
    <div>
      <Space style={{ width: "100%", justifyContent: "space-between", marginBottom: 20 }}>
        <div><Title level={2}>Kết quả của tôi</Title><Text type="secondary">Điểm số được cập nhật sau khi bài làm được chấm tự động.</Text></div>
        <Button icon={<ReloadOutlined />} onClick={load}>Tải lại</Button>
      </Space>
      <Card>
        {loading ? <div style={{ padding: 32, textAlign: "center" }}><Spin /></div> : (
          <Table rowKey="id" columns={columns} dataSource={rows} pagination={{ pageSize: 8 }}
            locale={{ emptyText: <Empty description="Bạn chưa có kết quả nào" /> }} />
        )}
      </Card>
    </div>
  );
}
