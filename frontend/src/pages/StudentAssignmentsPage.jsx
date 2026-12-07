import { useCallback, useEffect, useState } from "react";
import dayjs from "dayjs";
import { Button, Card, Empty, message, Space, Spin, Table, Tag, Typography } from "antd";
import { PlayCircleOutlined, ReloadOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

const { Title, Text } = Typography;
const getId = (item) => item?.id || item?._id || "";
const statusText = { scheduled: "Chưa đến giờ", active: "Đang mở", closed: "Đã kết thúc" };
const getError = (error) => error?.response?.data?.detail || error?.message || "Không thể thực hiện thao tác";

export default function StudentAssignmentsPage() {
  const navigate = useNavigate();
  const [rows, setRows] = useState([]);
  const [completedAssignments, setCompletedAssignments] = useState({});
  const [loading, setLoading] = useState(false);
  const [startingId, setStartingId] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [assignmentResponse, resultResponse] = await Promise.all([
        api.get("/assignments/"),
        api.get("/results/"),
      ]);
      setRows(Array.isArray(assignmentResponse.data?.data) ? assignmentResponse.data.data : []);
      const resultRows = Array.isArray(resultResponse.data?.data) ? resultResponse.data.data : [];
      setCompletedAssignments(Object.fromEntries(
        resultRows
          .filter((item) => ["submitted", "expired"].includes(item.status))
          .map((item) => [item.assignment_id, item])
      ));
    } catch (error) {
      message.error(getError(error));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const start = async (row) => {
    const id = getId(row);
    setStartingId(id);
    try {
      const response = await api.post(`/attempts/assignments/${id}/start`);
      const attemptId = response.data?.data?.attempt?.id || response.data?.data?.attempt?._id;
      if (!attemptId) throw new Error("Máy chủ không trả về ID lượt làm bài");
      navigate(`/attempts/${attemptId}`);
    } catch (error) {
      message.error(getError(error));
      await load();
    } finally {
      setStartingId("");
    }
  };

  const columns = [
    { title: "Bài tập", dataIndex: "title", key: "title" },
    { title: "Thời gian bắt đầu", dataIndex: "start_at", key: "start_at", render: (v) => v ? dayjs(v).format("DD/MM/YYYY HH:mm") : "—" },
    { title: "Hạn nộp", dataIndex: "due_at", key: "due_at", render: (v) => v ? dayjs(v).format("DD/MM/YYYY HH:mm") : "—" },
    { title: "Trạng thái", dataIndex: "status", key: "status", render: (v) => <Tag color={v === "active" ? "success" : v === "closed" ? "default" : "processing"}>{statusText[v] || v}</Tag> },
    {
      title: "Thao tác", key: "action",
      render: (_, row) => (
        <Button type="primary" icon={<PlayCircleOutlined />}
          disabled={row.status !== "active" || Boolean(completedAssignments[getId(row)])}
          loading={startingId === getId(row)} onClick={() => start(row)}>
          {completedAssignments[getId(row)] ? "Đã nộp" : "Bắt đầu / tiếp tục"}
        </Button>
      ),
    },
  ];

  return (
    <div>
      <Space style={{ width: "100%", justifyContent: "space-between", marginBottom: 20 }}>
        <div><Title level={2}>Bài tập của tôi</Title><Text type="secondary">Các đề thi được giao cho lớp của bạn.</Text></div>
        <Button icon={<ReloadOutlined />} onClick={load}>Tải lại</Button>
      </Space>
      <Card>
        {loading ? <div style={{ padding: 32, textAlign: "center" }}><Spin /></div> : (
          <Table rowKey={(row) => getId(row)} columns={columns} dataSource={rows} scroll={{ x: 800 }}
            pagination={{ pageSize: 8 }} locale={{ emptyText: <Empty description="Hiện chưa có bài tập được giao" /> }} />
        )}
      </Card>
    </div>
  );
}
