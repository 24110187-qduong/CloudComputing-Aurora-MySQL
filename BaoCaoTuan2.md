# BÁO CÁO TIẾN ĐỘ TUẦN 1: ĐỒ ÁN CUỐI KỲ CLOUD COMPUTING

**ĐỀ TÀI:** AURORA MYSQL: READER ENDPOINT, AUTO SCALING REPLICA, AND READ/WRITE SEPARATION

**Thông tin sinh viên:**
* **Sinh viên thực hiện:** Bùi Quý Dương
* **Mã số sinh viên (MSSV):** 24110187
* **Lớp học phần:** CLCO330179_24_2_04
* **Giảng viên hướng dẫn:** Thầy Huỳnh Xuân Phụng
* **Thời gian thực hiện:** Tuần 1 (12/12/2026 – 18/12/2026)
* **Github:** https://github.com/24110187-qduong/CloudComputing-Aurora-MySQL.git

---

## 1. MỤC TIÊU VÀ PHẠM VI TUẦN 2

Tiếp nối hạ tầng mạng Multi-AZ và bảo mật phân lớp đã hoàn thiện ở Tuần 1 (`aurora-lab-vpc`, `App-SG`, `Aurora-DB-SG`, `aurora-db-subnet-group`), mục tiêu trọng tâm của Tuần 2 là triển khai các tính năng lõi trên AWS và kiểm thử từng thành phần riêng lẻ:
* Lưu trữ thông tin đăng nhập cơ sở dữ liệu bảo mật trên AWS Secrets Manager.
* Khởi tạo cụm Provisioned Amazon Aurora MySQL (`db.t3.medium`, gồm 1 Primary Writer và 1 Read Replica, không dùng Aurora Serverless).
* Triển khai máy chủ ứng dụng EC2 App Server (`t3.micro` / `t3.small`) sử dụng `LabInstanceProfile`.
* Xây dựng và chạy thực nghiệm script Python kiểm chứng cơ chế Phân tách luồng Đọc/Ghi (Read/Write Separation) giữa Cluster Endpoint và Reader Endpoint.
* Dọn dẹp tài nguyên tính phí sau phiên thực hành để bảo toàn ngân sách Learner Lab.

---

## 2. TÌM HIỂU VÀ ỨNG DỤNG CÁC THÀNH PHẦN LÕI (THEO Ý HIỂU)

* **AWS Secrets Manager:** Thay vì ghi cứng (hardcode) `username` và `password` của database trực tiếp vào mã nguồn Python, ứng dụng trên EC2 sẽ mượn quyền từ `LabInstanceProfile` gọi API `GetSecretValue` tới Secrets Manager để lấy thông tin đăng nhập động khi chạy. Cách này giúp tăng tính bảo mật và dễ dàng thay đổi mật khẩu về sau mà không cần sửa code.
* **Provisioned Aurora MySQL Cluster (Multi-AZ):** Cụm được khởi tạo trên `aurora-db-subnet-group` (2 Private Subnets ở `us-east-1a` và `us-east-1b`) để cô lập hoàn toàn khỏi Internet. Hai node `db.t3.medium` gồm Writer (`read_only = 0`) và Reader (`read_only = 1`) cùng truy cập chung một lớp lưu trữ phân tán (Shared Storage Volume), giúp dữ liệu vừa ghi vào Writer lập tức đồng bộ sang Reader mà không cần sao chép thủ công.
* **Kiểm chứng Phân tách Đọc/Ghi qua Endpoint:**
  * **Cluster Endpoint (Writer):** Luôn trỏ tới Primary Writer node để thực hiện các lệnh tạo bảng (`CREATE TABLE`) và ghi dữ liệu (`INSERT`).
  * **Reader Endpoint (Reader):** Phân phối các truy vấn đọc (`SELECT`) sang Read Replica node. Khi in biến hệ thống `@@hostname` và `@@innodb_read_only` của cả 2 kết nối, sự khác nhau về tên máy chủ và giá trị `read_only` (`0` so với `1`) chính là bằng chứng rõ ràng nhất cho thấy luồng đọc và ghi đã được tách biệt hoàn toàn.

---

## 3. KẾT QUẢ TRIỂN KHAI THỰC TẾ TRÊN AWS LEARNER LAB

### 3.1. Bảng thông số các tài nguyên triển khai trong Tuần 2

| Tên tài nguyên | Dịch vụ AWS | Thông số cấu hình chính | Vị trí / Bảo mật | Tags áp dụng |
| :--- | :--- | :--- | :--- | :--- |
| `aurora-lab/db-credentials` | Secrets Manager | Key/value: `username`, `password` (`aws/secretsmanager`) | Region `us-east-1` | `Project`, `Owner` |
| `aurora-lab-cluster` | Amazon Aurora MySQL | Engine: Aurora MySQL 3.x (Provisioned), DB: `shopdb` | `aurora-db-subnet-group`, `Aurora-DB-SG` (Public access: **No**) | `Project`, `Owner` |
| Writer & Reader Instances | Amazon Aurora MySQL | Class: `db.t3.medium` (1 Writer + 1 Reader) | Multi-AZ (`us-east-1a`, `us-east-1b`) | `Project`, `Owner` |
| `aurora-app-server` | Amazon EC2 | Amazon Linux 2023, `t3.micro`, IAM: `LabInstanceProfile` | `aurora-lab-subnet-public1`, `App-SG` | `Project`, `Owner` |

### 3.2. Kết quả kiểm thử ứng dụng Python (`test_rw_separation.py`)
Sau khi cài đặt `python3-pip`, `mysql-connector-python` và `boto3` trên EC2, tiến hành chạy script `test_rw_separation.py` để:
1. Lấy credentials động từ secret `aurora-lab/db-credentials`.
2. Kết nối tới **Cluster Endpoint** để tạo bảng `orders`, ghi một bản ghi mới (`INSERT`) và in ra `@@hostname`, `@@innodb_read_only`.
3. Kết nối tới **Reader Endpoint** để truy vấn lại 3 bản ghi mới nhất (`SELECT`) và in ra `@@hostname`, `@@innodb_read_only`.

**Kết quả ghi nhận (Đạt yêu cầu):**
* Kết nối `[WRITE]` trả về `read_only = 0` và ghi thành công bản ghi mới vào `shopdb.orders` trên Writer node.
* Kết nối `[READ ]` trả về `read_only = 1` với `@@hostname` khác hoàn toàn Writer node, chứng minh luồng đọc đã đi sang Read Replica.
* Dữ liệu vừa `INSERT` ở Writer lập tức xuất hiện đầy đủ khi `SELECT` từ Reader.

### 3.3. Dọn dẹp tài nguyên sau phiên thực hành
Tuân thủ quy định bắt buộc của đồ án để tiết kiệm ngân sách AWS Learner Lab:
* Đã thực hiện xóa các DB instance (**Reader** trước, **Writer** sau) và cụm `aurora-lab-cluster` (bỏ chọn *Create final snapshot*).
* Đã dừng (Stop) EC2 `aurora-app-server`.
* Giữ nguyên hạ tầng nền tảng miễn phí (`aurora-lab-vpc`, Subnets, Security Groups, DB Subnet Group và Secrets Manager) để sẵn sàng triển khai sau.

---

## 4. NHẬT KÝ CÔNG VIỆC CHI TIẾT TUẦN 2

| STT | Công việc thực hiện chi tiết  | Thời gian | 
| :---: | :---  | :---: |
| 1 | Khởi tạo secret `aurora-lab/db-credentials` trên AWS Secrets Manager và gắn thẻ `Project`, `Owner`. |  **0.5 giờ** |
| 2 | Cấu hình và khởi tạo Provisioned Aurora MySQL Cluster (`aurora-lab-cluster`, `db.t3.medium`, 1 Writer + 1 Reader) trong Private Subnets. | **1.5 giờ** |
| 3 | Khởi tạo máy chủ `aurora-app-server` (EC2 `t3.micro`) trên Public Subnet, gắn `App-SG` và `LabInstanceProfile`. | **0.5 giờ** |
| 4 | Cài đặt môi trường Python và các thư viện (`mysql-connector-python`, `boto3`) trên EC2; kiểm tra quyền đọc Secrets Manager. | **0.5 giờ** |
| 5 | Viết và gỡ lỗi script `test_rw_separation.py` tích hợp Secrets Manager và phân tách 2 kết nối Writer/Reader. |  **1.0 giờ** |
| 6 | Chạy thực nghiệm phân tách Đọc/Ghi, kiểm chứng `@@hostname`, `@@innodb_read_only` và sự đồng bộ dữ liệu trên bảng `orders`. |  **1.0 giờ** |
| 7 | Tổng hợp hình ảnh, viết báo cáo tiến độ Tuần 2 định dạng Markdown (`.md`) và đẩy toàn bộ lên repository GitHub. | **3 giờ** |

---


## 5. DANH MỤC HÌNH ẢNH MINH CHỨNG TUẦN 2


**Hình 2.1: Secret `aurora-lab/db-credentials` trên AWS Secrets Manager**
![AWS Secrets Manager](images/aurora-lab_db-credentials.png)

**Hình 2.2: Cụm `aurora-lab-cluster` (`db.t3.medium`) với 1 Writer và 1 Reader trên RDS Console**
![Aurora MySQL Cluster](images/aurora-lab-cluster.png)

**Hình 2.3: Cluster Endpoint (Writer) và Reader Endpoint (Reader) tại mục Connectivity & security**
![Aurora Endpoints](images/WriterEndpoint.png)
![Aurora Endpoints](images/ReaderEndpoint.png)

**Hình 2.4: Kết quả chạy `test_rw_separation.py` trên Terminal EC2 (chứng minh 2 `@@hostname` khác nhau, `read_only=0` và `read_only=1`)**
![Test Read/Write Separation](images/test_rw_output.png)

---

## 6. KẾ HOẠCH THỰC HIỆN TUẦN 3
* Cấu hình Replica Auto Scaling cho Aurora Cluster dựa trên chỉ số `CPUUtilization` (giám sát qua Amazon CloudWatch).
* Dùng công cụ tạo tải (`sysbench` hoặc script Python đa luồng) bắn truy vấn `SELECT` liên tục vào Reader Endpoint để kích hoạt tự động thêm Read Replica thứ 2.
* Thực hiện kiểm thử Failover thủ công và viết script đo thời gian gián đoạn thực tế của hệ thống.