import { useCallback, useEffect, useMemo, useState } from "react";
import dayjs from "dayjs";
import {
  Button, Card, Col, DatePicker, Empty, Form, Input, message,
  Modal, Popconfirm, Row, Select, Space, Spin, Table, Tag, Typography,
} from "antd";
import { PlusOutlined, ReloadOutlined, DeleteOutlined } from "@ant-design/icons";
import api from "../services/api";

const { Title, Text } = Typography;

const getId = (item) => item?.id || item?._id || "";
const getError = (error, fallback) =>
  error?.response?.data?.detail || error?.response?.data?.message || error?.message || fallback;

const statusLabel = {
  scheduled: "Sắp diễn ra",
  active: "Đang mở",
  closed: "Đã kết thúc",
};

export default function AssignmentsPage() {
  const [form] = Form.useForm();
  const [assignments, setAssignments] = useState([]);
  const [classes, setClasses] = useState([]);
  const [exams, setExams] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [open, setOpen] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [assignmentRes, classRes, examRes] = await Promise.all([
        api.get("/assignments/"),
        api.get("/classes/"),
        api.get("/exams/"),
      ]);
      setAssignments(Array.isArray(assignmentRes.data?.data) ? assignmentRes.data.data : []);
      setClasses(Array.isArray(classRes.data?.data) ? classRes.data.data : []);
      const examData = Array.isArray(examRes.data?.data) ? examRes.data.data : [];
      setExams(examData.filter((exam) => exam.status === "published"));
    } catch (error) {
      message.error(getError(error, "Không thể tải dữ liệu bài tập"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => { void loadData(); }, 0);
    return () => window.clearTimeout(timer);
  }, [loadData]);

  const classMap = useMemo(
    () => Object.fromEntries(classes.map((item) => [getId(item), item.name || getId(item)])),
    [classes]
  );

  const examMap = useMemo(
    () => Object.fromEntries(exams.map((item) => [getId(item), item])),
    [exams]
  );

  const handleCreate = async (values) => {
    setSaving(true);
    try {
      await api.post("/assignments/", {
        title: values.title.trim(),
        exam_id: values.exam_id,
        class_ids: values.class_ids,
        start_at: values.start_at.toISOString(),
        due_at: values.due_at.toISOString(),
      });
      message.success("Giao đề thành công!");
      setOpen(false);
      form.resetFields();
      await loadData();
    } catch (error) {
      message.error(getError(error, "Không thể giao đề"));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (record) => {
    try {
      await api.delete(`/assignments/${getId(record)}`);
      message.success("Đã xóa bài giao");
      await loadData();
    } catch (error) {
      message.error(getError(error, "Không thể xóa bài giao"));
    }
  };

  const columns = [
    { title: "Tên bài giao", dataIndex: "title", key: "title" },
    {
      title: "Đề thi", key: "exam",
      render: (_, row) => examMap[row.exam_id]?.title || row.exam_id,
    },
    {
      title: "Lớp nhận", dataIndex: "class_ids", key: "classes",
      render: (ids = []) => <Space wrap>{ids.map((id) => <Tag key={id}>{classMap[id] || id}</Tag>)}</Space>,
    },
    {
      title: "Bắt đầu", dataIndex: "start_at", key: "start_at",
      render: (value) => value ? dayjs(value).format("DD/MM/YYYY HH:mm") : "—",
    },
    {
      title: "Hạn nộp", dataIndex: "due_at", key: "due_at",
      render: (value) => value ? dayjs(value).format("DD/MM/YYYY HH:mm") : "—",
    },
    {
      title: "Trạng thái", dataIndex: "status", key: "status",
      render: (value) => <Tag color={value === "active" ? "success" : value === "closed" ? "default" : "processing"}>{statusLabel[value] || value}</Tag>,
    },
    {
      title: "Thao tác", key: "actions",
      render: (_, row) => (
        <Popconfirm
          title="Xóa bài giao này?"
          description="Chỉ có thể xóa khi chưa có học sinh bắt đầu làm bài."
          onConfirm={() => handleDelete(row)}
          okText="Xóa" cancelText="Hủy"
        >
          <Button danger type="text" icon={<DeleteOutlined />} />
        </Popconfirm>
      ),
    },
  ];

  return (
    <div>
      <Row justify="space-between" align="middle" gutter={[12, 12]} style={{ marginBottom: 20 }}>
        <Col>
          <Title level={2}>Quản lý bài tập</Title>
          <Text type="secondary">Giao đề đã xuất bản cho lớp và theo dõi thời hạn làm bài.</Text>
        </Col>
        <Col>
          <Space>
            <Button icon={<ReloadOutlined />} onClick={loadData}>Tải lại</Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => { form.resetFields(); setOpen(true); }}>Giao đề</Button>
          </Space>
        </Col>
      </Row>

      <Card title="Danh sách bài đã giao">
        {loading ? <div style={{ textAlign: "center", padding: 32 }}><Spin /></div> : (
          <Table rowKey={(row) => getId(row)} columns={columns} dataSource={assignments} scroll={{ x: 950 }}
            locale={{ emptyText: <Empty description="Chưa có bài tập nào được giao" /> }}
            pagination={{ pageSize: 8, showSizeChanger: false }} />
        )}
      </Card>

      <Modal title="Giao đề thi cho lớp" open={open} onCancel={() => setOpen(false)}
        onOk={() => form.submit()} confirmLoading={saving} okText="Giao đề" cancelText="Hủy" destroyOnHidden>
        <Form form={form} layout="vertical" onFinish={handleCreate}
          initialValues={{ start_at: dayjs(), due_at: dayjs().add(7, "day") }}>
          <Form.Item name="title" label="Tên bài giao" rules={[{ required: true, whitespace: true, message: "Nhập tên bài giao" }]}>
            <Input placeholder="Ví dụ: Kiểm tra chương I" />
          </Form.Item>
          <Form.Item name="exam_id" label="Đề thi đã xuất bản" rules={[{ required: true, message: "Chọn đề thi" }]}>
            <Select showSearch optionFilterProp="label" placeholder="Chọn đề thi"
              options={exams.map((exam) => ({ value: getId(exam), label: `${exam.title} — Khối ${exam.grade}` }))} />
          </Form.Item>
          <Form.Item name="class_ids" label="Lớp nhận bài" rules={[{ required: true, message: "Chọn ít nhất một lớp" }]}>
            <Select mode="multiple" placeholder="Chọn lớp" options={classes.map((item) => ({ value: getId(item), label: item.name }))} />
          </Form.Item>
          <Form.Item name="start_at" label="Thời gian bắt đầu" rules={[{ required: true, message: "Chọn thời gian bắt đầu" }]}>
            <DatePicker showTime style={{ width: "100%" }} format="DD/MM/YYYY HH:mm" />
          </Form.Item>
          <Form.Item name="due_at" label="Hạn nộp" rules={[{ required: true, message: "Chọn hạn nộp" }]}>
            <DatePicker showTime style={{ width: "100%" }} format="DD/MM/YYYY HH:mm" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
