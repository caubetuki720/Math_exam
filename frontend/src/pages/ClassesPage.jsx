import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Button, Card, Col, Form, Input, message, Modal, Popconfirm, Row,
  Space, Spin, Table, Typography,
} from "antd";
import { PlusOutlined, EditOutlined, DeleteOutlined, EyeOutlined, ReloadOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

const { Title, Text } = Typography;
const { TextArea } = Input;
const getId = (item) => item?.id || item?._id || "";
const getError = (error) => error?.response?.data?.detail || error?.message || "Không thể thực hiện thao tác";

export default function ClassesPage() {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const [classes, setClasses] = useState([]);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [classResponse, memberResponse] = await Promise.all([
        api.get("/classes/"),
        api.get("/class-members/"),
      ]);
      setClasses(Array.isArray(classResponse.data?.data) ? classResponse.data.data : []);
      setMembers(Array.isArray(memberResponse.data?.data) ? memberResponse.data.data : []);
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

  const rows = useMemo(() => classes.map((item) => ({
    ...item,
    key: getId(item),
    student_count: members.filter((member) => member.class_id === getId(item)).length,
  })), [classes, members]);

  const save = async (values) => {
    setSaving(true);
    try {
      if (editing) {
        await api.put(`/classes/${getId(editing)}`, values);
        message.success("Cập nhật lớp học thành công!");
      } else {
        await api.post("/classes/", values);
        message.success("Tạo lớp học thành công!");
      }
      setOpen(false);
      setEditing(null);
      form.resetFields();
      await load();
    } catch (error) {
      message.error(getError(error));
    } finally {
      setSaving(false);
    }
  };

  const remove = async (row) => {
    try {
      await api.delete(`/classes/${getId(row)}`);
      message.success("Đã xóa lớp học");
      await load();
    } catch (error) {
      message.error(getError(error));
    }
  };

  const columns = [
    { title: "Tên lớp", dataIndex: "name", key: "name" },
    { title: "Mô tả", dataIndex: "description", key: "description", render: (v) => v || "—" },
    { title: "Số học sinh", dataIndex: "student_count", key: "student_count", align: "center" },
    {
      title: "Thao tác", key: "actions",
      render: (_, row) => (
        <Space>
          <Button type="link" icon={<EyeOutlined />} onClick={() => navigate(`/classes/${getId(row)}`)}>Chi tiết</Button>
          <Button type="link" icon={<EditOutlined />} onClick={() => {
            setEditing(row);
            form.setFieldsValue({ name: row.name, description: row.description });
            setOpen(true);
          }}>Sửa</Button>
          <Popconfirm title="Xóa lớp học này?" onConfirm={() => remove(row)} okText="Xóa" cancelText="Hủy">
            <Button type="link" danger icon={<DeleteOutlined />}>Xóa</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Row justify="space-between" align="middle" gutter={[12, 12]} style={{ marginBottom: 20 }}>
        <Col><Title level={2}>Quản lý lớp học</Title><Text type="secondary">Danh sách lớp và sĩ số lấy từ dữ liệu hệ thống.</Text></Col>
        <Col><Space><Button icon={<ReloadOutlined />} onClick={load}>Tải lại</Button><Button type="primary" icon={<PlusOutlined />} onClick={() => {
          setEditing(null); form.resetFields(); setOpen(true);
        }}>Tạo lớp học</Button></Space></Col>
      </Row>
      <Row gutter={[16, 16]} style={{ marginBottom: 20 }}>
        <Col xs={24} sm={12}><Card><Text type="secondary">Tổng số lớp</Text><Title level={2}>{classes.length}</Title></Card></Col>
        <Col xs={24} sm={12}><Card><Text type="secondary">Tổng thành viên lớp</Text><Title level={2}>{members.length}</Title></Card></Col>
      </Row>
      <Card title="Danh sách lớp">
        {loading ? <div style={{ padding: 32, textAlign: "center" }}><Spin /></div> : (
          <Table rowKey="key" columns={columns} dataSource={rows} scroll={{ x: 800 }} pagination={{ pageSize: 8 }}
            locale={{ emptyText: "Chưa có lớp học nào" }} />
        )}
      </Card>
      <Modal title={editing ? "Cập nhật lớp học" : "Tạo lớp học"} open={open}
        onCancel={() => { setOpen(false); setEditing(null); form.resetFields(); }}
        onOk={() => form.submit()} confirmLoading={saving} okText={editing ? "Lưu thay đổi" : "Tạo lớp"} cancelText="Hủy" destroyOnHidden>
        <Form form={form} layout="vertical" onFinish={save}>
          <Form.Item name="name" label="Tên lớp" rules={[{ required: true, whitespace: true, message: "Nhập tên lớp" }]}>
            <Input placeholder="Ví dụ: Toán 10A1" />
          </Form.Item>
          <Form.Item name="description" label="Mô tả"><TextArea rows={3} /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
