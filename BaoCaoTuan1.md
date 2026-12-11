# BÁO CÁO TIẾN ĐỘ TUẦN 1: ĐỒ ÁN CUỐI KỲ CLOUD COMPUTING

**ĐỀ TÀI:** AURORA MYSQL: READER ENDPOINT, AUTO SCALING REPLICA, AND READ/WRITE SEPARATION

**Thông tin sinh viên:**
* **Sinh viên thực hiện:** Bùi Quý Dương
* **Mã số sinh viên (MSSV):** 24110187
* **Lớp học phần:** CLCO330179_24_2_04
* **Giảng viên hướng dẫn:** Thầy Huỳnh Xuân Phụng
* **Thời gian thực hiện:** Tuần 1 (04/12/2026 – 11/12/2026)

---

## 1. MỤC TIÊU VÀ PHẠM VI TUẦN 1

Tuần 1, Thực hiện 2 công việc: nghiên cứu lý thuyết cơ chế hoạt động của cụm cơ sở dữ liệu Amazon Aurora MySQL và thiết kế bản vẽ kiến trúc phân tách Đọc/Ghi, kết hợp thực hành dựng hạ tầng mạng Multi-AZ, thiết lập bảo mật phân lớp và kiểm chứng quyền hạn thực thi trên môi trường AWS Learner Lab (tài khoản `0734-1569-2668`).

---

## 2. TÌM HIỂU CÁC DỊCH VỤ AWS VÀ CƠ CHẾ HOẠT ĐỘNG (THEO Ý HIỂU)

### a) Nhóm định tuyến và lưu trữ cơ sở dữ liệu (Amazon Aurora MySQL)
* **Kiến trúc tách biệt Compute và Storage:** Khác với MySQL truyền thống lưu dữ liệu dính liền với từng máy chủ, Aurora dùng chung một vùng lưu trữ phân tán duy nhất (Shared Storage Volume) tự động sao lưu 6 bản trên 3 Availability Zones. Nhờ đó, khi thêm máy chủ đọc mới (Read Replica), dữ liệu không cần phải copy lại từ đầu nên khởi tạo rất nhanh.
* **Cluster Endpoint (Cổng Ghi - Writer):** Là một địa chỉ DNS cố định luôn trỏ thẳng vào máy chủ chính (Primary Instance). Mọi lệnh thêm, sửa, xóa dữ liệu (`INSERT`, `UPDATE`, `DELETE`) từ ứng dụng đều đi qua cổng này. Nếu máy chủ chính gặp sự cố, Aurora tự động bầu chọn một Read Replica lên thay thế và giữ nguyên địa chỉ Cluster Endpoint nên code ứng dụng không cần phải sửa lại.
* **Reader Endpoint (Cổng Đọc - Reader):** Là địa chỉ DNS đóng vai trò như bộ cân bằng tải tự động cho các truy vấn đọc (`SELECT`). Mỗi khi ứng dụng mở kết nối mới tới Reader Endpoint, hệ thống sẽ tự động chia đều sang các Read Replica đang rảnh rỗi để tránh nghẽn cổ chai.

### b) Nhóm tự động mở rộng (Replica Auto Scaling)
* **Amazon CloudWatch & Application Auto Scaling:** Đóng vai trò như bộ cảm biến đo nhịp tim của hệ thống. Khi lượng người dùng truy vấn đọc tăng đột biến làm mức sử dụng CPU (`CPUUtilization`) trung bình của nhóm Read Replica vượt ngưỡng quy định (ví dụ > 60%), hệ thống tự động nhân bản thêm Read Replica mới để gánh tải, và tự động thu hồi (xóa bớt) khi vắng khách để tiết kiệm ngân sách $50 của Learner Lab.

### c) Nhóm hạ tầng mạng và bảo mật phân lớp
* **Amazon VPC Multi-AZ & Subnets:** Chia mạng thành 2 khu vực rõ rệt trên 2 vùng sẵn sàng (`us-east-1a` và `us-east-1b`). **Public Subnets** là mặt tiền hướng ra Internet để đặt máy chủ ứng dụng (EC2), còn **Private Subnets** là khu vực nội bộ khép kín (gom trong `aurora-db-subnet-group`) để giấu hoàn toàn cụm cơ sở dữ liệu Aurora khỏi mọi kết nối từ bên ngoài.
* **Security Groups (`App-SG` & `Aurora-DB-SG`):** Đóng vai trò như hai lớp cửa bảo vệ. Lớp ngoài (`App-SG`) chỉ mở cổng `22` (SSH) và `80` (HTTP) cho quản trị viên và người dùng. Lớp trong (`Aurora-DB-SG`) khóa chặt mọi đường vào từ Internet, chỉ mở duy nhất cổng `3306` cho phép các máy chủ thuộc nhóm `App-SG` đi vào.
* **IAM `LabRole` & AWS Secrets Manager:** Vì AWS Learner Lab khóa quyền tạo Role mới, máy chủ ứng dụng EC2 sẽ mượn quyền `LabRole` có sẵn để gọi tới **Secrets Manager** lấy mật khẩu đăng nhập database một cách bảo mật, tránh viết cứng mật khẩu trong mã nguồn.

### d) Bảng so sánh luồng xử lý và trạng thái các thành phần chính

| Thành phần / Endpoint | Vai trò xử lý | Giao thức / Cổng | Lưu ý vận hành thực tế trên Learner Lab |
| :--- | :--- | :---: | :--- |
| **Cluster Endpoint** | Xử lý toàn bộ truy vấn Ghi (`INSERT/UPDATE/DELETE`) | MySQL (`3306`) | Luôn trỏ về 1 Primary Writer Instance duy nhất; tự động Failover < 30s khi có sự cố. |
| **Reader Endpoint** | Cân bằng tải các truy vấn Đọc (`SELECT`) | MySQL (`3306`) | Phân phối kết nối mới tới các Read Replica; tự cập nhật danh sách khi Auto Scaling hoạt động. |
| **EC2 App Server** | Chạy ứng dụng Web/Script phân tách luồng Đọc/Ghi | SSH (`22`), HTTP (`80`) | Đặt tại Public Subnet để giao tiếp Internet qua IGW, không dùng NAT Gateway tốn phí. |
| **Aurora DB Cluster** | Lưu trữ và xử lý dữ liệu quan hệ hiệu năng cao | MySQL (`3306`) | Nằm trong Private Subnets; sử dụng cấu hình `db.t3.medium` và dừng/xóa sau khi test để tiết kiệm phí. |

---

## 3. THIẾT KẾ KIẾN TRÚC TỔNG THỂ VÀ QUY TẮC VẬN HÀNH

Sơ đồ kiến trúc tổng quát của hệ thống được thiết kế theo mô hình Multi-AZ bảo mật 2 lớp, phân tách rõ luồng ứng dụng và luồng dữ liệu:

![Sơ đồ kiến trúc tổng thể hệ thống Aurora MySQL](images/architecture.png)

**Quy ước chuẩn cho đồ án được thống nhất ngay từ Tuần 1:**
* **Region triển khai:** Cố định tại `us-east-1` (N. Virginia).
* **Bộ Tag chuẩn:** `Project = Aurora-MySQL-Lab`, `Owner = BuiQuyDuong`.
* **Quy hoạch dải mạng (`10.0.0.0/16`):**
  * **AZ `us-east-1a`:** Public Subnet 1 (`10.0.0.0/24`) và Private Subnet 1 (`10.0.1.0/24`).
  * **AZ `us-east-1b`:** Public Subnet 2 (`10.0.2.0/24`) và Private Subnet 2 (`10.0.3.0/24`).

---

## 4. KẾT QUẢ THỰC HÀNH NỀN TẢNG TRÊN AWS LEARNER LAB

Tiến hành kiểm tra và dựng các thành phần hạ tầng mạng và bảo mật nền tảng trên tài khoản Learner Lab:

* **Kiểm tra IAM `LabRole`:** Xác nhận `LabRole` tồn tại sẵn trong tài khoản và kiểm tra danh sách các chính sách quản lý (`AmazonSSMManagedInstanceCore`, các policy hệ thống), đảm bảo đủ quyền thao tác với EC2, RDS, Secrets Manager và CloudWatch.
* **Khởi tạo hạ tầng mạng Multi-AZ (`aurora-lab-vpc`):** Tạo mới VPC (`vpc-0ca2d73554ddd84cc`) với dải CIDR `10.0.0.0/16`, chia thành 2 Public Subnets và 2 Private Subnets trên 2 AZ (`us-east-1a`, `us-east-1b`), gắn Internet Gateway (`aurora-lab-igw`) và cấu hình bảng định tuyến `aurora-lab-rtb-public`.
* **Thiết lập bảo mật 2 lớp (Security Groups):** Khởi tạo `App-SG` (mở cổng `22` và `80` từ `0.0.0.0/0`) và `Aurora-DB-SG` (chỉ mở cổng `3306` nhận lưu lượng nội bộ từ nguồn `App-SG`).
* **Tạo DB Subnet Group & Kiểm soát chi phí:** Gom nhóm 2 Private Subnets vào `aurora-db-subnet-group` trên RDS Console, gắn đủ bộ Tag chuẩn và kiểm tra Console Home xác nhận tổng chi phí phát sinh ở mức **$0.00** trước khi đóng phiên làm việc.

---

## 5. NHẬT KÝ CÔNG VIỆC CHI TIẾT TUẦN 1

| STT | Công việc thực hiện chi tiết | Thời gian | Trạng thái |
| :---: | :--- | :---: | :---: |
| 1 | Tìm hiểu yêu cầu đồ án, các giới hạn tài nguyên của môi trường AWS Academy Learner Lab | **1 giờ** | Hoàn thành |
| 2 | Tìm hiểu nghiên cứu kiến trúc và nguyên lý tách biệt lớp Compute & Storage trên Amazon Aurora MySQL. | **2 giờ** | Hoàn thành |
| 3 | Vẽ sơ đồ kiến trúc tổng thể hệ thống (tầng mạng VPC, phân luồng Read/Write, Auto Scaling Replica, Secrets Manager và CloudWatch). | **2.5 giờ** | Hoàn thành |
| 4 | Khởi tạo Security Group `App-SG` và `Aurora-DB-SG`  | **0.5 giờ** | Hoàn thành |
| 5 | Khởi tạo DB Subnet Group (`aurora-db-subnet-group`) | **0.5 giờ** | Hoàn thành |
| 6 | Tổng hợp toàn bộ ảnh chụp minh chứng, viết nội dung báo cáo Tuần 1 định dạng Markdown (`.md`) và đẩy lên repository GitHub. | **2.0 giờ** | Hoàn thành |
| | **Tổng thời gian thực hiện Tuần 1** | **8.5 giờ** | Hoàn thành |


---

## 6. DANH MỤC HÌNH ẢNH MINH CHỨNG TUẦN 1

**Hình 1.1: Kiểm tra quyền hạn `LabRole` trong IAM Console**
![Kiểm tra quyền hạn LabRole trong IAM Console](images/LabRole.png)

**Hình 1.2: Bản đồ tài nguyên mạng Multi-AZ `aurora-lab-vpc` (VPC Resource Map)**
![Bản đồ tài nguyên mạng Multi-AZ aurora-lab-vpc](images/aurora-lab-vpc.png)

**Hình 1.3: Cấu hình tường lửa phân lớp `App-SG` và `Aurora-DB-SG`**
![Cấu hình Security Group App-SG](images/App-SG.png)
![Cấu hình Security Group Aurora-DB-SG](images/Aurora-DB-SG.png)

**Hình 1.4: Cấu hình vùng mạng cơ sở dữ liệu `aurora-db-subnet-group`**
![Cấu hình DB Subnet Group](images/aurora-db-subnet-group.png)