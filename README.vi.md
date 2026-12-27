<div align="center">

# InsureSense

[English](README.md) &nbsp; / &nbsp; **Tiếng Việt**

**API phân tích nhu cầu so sánh bảo hiểm sức khỏe trên dữ liệu ngân hàng mô phỏng tại Việt Nam**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-JSON_API-008675?style=flat-square&logo=fastapi&logoColor=white)](api.py)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-Logistic_regression-CC7629?style=flat-square&logo=scikitlearn&logoColor=white)](train.py)
[![SQLite](https://img.shields.io/badge/SQLite-Batch_reports-285D86?style=flat-square&logo=sqlite&logoColor=white)](summary.sql)


[Chạy API](#chạy-api) &nbsp; · &nbsp; [Thuyết minh dự án](docs/PROJECT.vi.md) &nbsp; · &nbsp; [Yêu cầu mẫu](examples/history.json) &nbsp; · &nbsp; [Kết quả kiểm thử](#kết-quả-kiểm-thử)

</div>

## Giới thiệu dự án

InsureSense là **hệ thống backend viết bằng Python**. Hệ thống nhận diện các giao dịch có khả năng liên quan đến y tế, đối chiếu với thông tin bảo hiểm do khách hàng khai báo và ước tính khả năng họ sẽ yêu cầu so sánh các gói bảo hiểm sức khỏe.

### Cơ sở nghiên cứu

Trong [bài viết về số hóa hoạt động phân phối bảo hiểm qua ngân hàng tại Việt Nam](https://thitruongtaichinhtiente.vn/xu-huong-so-hoa-hoat-dong-bancassurance-khuyen-nghi-cho-viet-nam-28483.html) đăng năm 2020, **Phạm Xuân Hòe và Lê Phú Lộc** đề xuất ứng dụng dữ liệu lớn và học máy để gợi ý sản phẩm bảo hiểm sức khỏe và bảo hiểm nhân thọ phù hợp với từng khách hàng. Các tác giả nêu một số nguồn thông tin có thể tham khảo như hoàn cảnh gia đình, giao dịch thanh toán viện phí, học phí và các khoản tiết kiệm.

InsureSense thử nghiệm một phần ý tưởng này trên dữ liệu mô phỏng. Một mô hình phân loại nội dung giao dịch. Mô hình thứ hai chỉ dùng bốn tín hiệu từ hoạt động trên ứng dụng để dự đoán nhu cầu so sánh bảo hiểm sức khỏe. Thông tin gia đình, học phí và tiền tiết kiệm không tham gia vào dự đoán này. Dự án chưa xử lý bảo hiểm nhân thọ hay đề xuất sản phẩm cụ thể.

## Cùng một khoản viện phí, ba kết quả khác nhau

Một khách hàng thanh toán **403.000 đồng** tại bệnh viện. Họ có thể đang trả tiền thay người thân hoặc chờ công ty bảo hiểm hoàn trả. Chỉ dựa vào giao dịch này, ngân hàng chưa thể kết luận khách hàng có bảo hiểm hay chưa.

![Cùng một giao dịch có thể dẫn đến ba kết quả. Hệ thống cho phép so sánh nếu khách hàng khai báo chưa có bảo hiểm, yêu cầu xác nhận nếu chưa rõ và dừng xử lý nếu khách hàng rút lại sự đồng ý.](docs/review-vi.gif)

[Sơ đồ động về kiến trúc hệ thống](docs/architecture-vi.gif) · [Xem cách hai mô hình xử lý ví dụ này](docs/PROJECT.vi.md)

## API trả lời những câu hỏi nào?

| Câu hỏi | Cách xử lý |
| --- | --- |
| Giao dịch có liên quan đến y tế không? | Mô hình phân tích nội dung giao dịch bằng tiếng Việt, có dấu hoặc không dấu. |
| Khách hàng có đáp ứng cả ba điều kiện không? | Khách hàng đồng ý cho phân tích, khai báo chưa có bảo hiểm và có ít nhất một giao dịch được gắn nhãn y tế trong 90 ngày trước ngày đánh giá. |
| Khách hàng có khả năng yêu cầu so sánh trong 30 ngày tới không? | Mô hình sử dụng số phiên truy cập, số lượt xem trang so sánh, việc lưu bảng so sánh và số ngày kể từ lần truy cập gần nhất. Số tiền chi cho y tế không ảnh hưởng đến điểm dự đoán. |

Bộ dữ liệu mô phỏng có **15.000 khách hàng** và **149.904 giao dịch ghi nợ**. Trong nhóm minh họa gồm 2.000 khách hàng, có **111 hồ sơ** đáp ứng cả ba điều kiện.

![Trong 2.000 hồ sơ, 1.547 khách hàng đồng ý cho phân tích, 231 người trong nhóm này khai báo chưa có bảo hiểm và 111 người có giao dịch được gắn nhãn y tế.](docs/cohort-vi.png)

## Chạy API

Dự án đã có sẵn [trọng số mô hình ở định dạng JSON](models/weights.json). Bạn có thể chạy API ngay mà không cần tạo dữ liệu hoặc cài scikit-learn.

**Windows PowerShell** · Python 3.12

```powershell
git clone https://github.com/Marsbansiti/InsureSense.git
cd InsureSense
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000
```

<details>
<summary><strong>macOS hoặc Linux</strong></summary>

```bash
git clone https://github.com/Marsbansiti/InsureSense.git
cd InsureSense
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

</details>

<details>
<summary><strong>Docker</strong></summary>

Tạo và chạy dịch vụ từ thư mục gốc của dự án.

```bash
docker build -t insuresense .
docker run --rm -p 127.0.0.1:8000:8000 insuresense
```

</details>



Mở thêm một cửa sổ dòng lệnh tại thư mục dự án. Trên Windows, dùng `curl.exe` như bên dưới. Trên macOS hoặc Linux, thay bằng `curl`.

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe -H "Content-Type: application/json" --data-binary "@examples/history.json" http://127.0.0.1:8000/review/history
```


### Đọc kết quả

Trong ba [giao dịch mẫu](examples/history.json), một giao dịch nằm ngoài khoảng 90 ngày và một giao dịch là khoản thanh toán tại nhà sách. Chỉ khoản viện phí được tính vào tổng chi phí y tế ước tính. Các số thập phân dưới đây đã được làm tròn.

```json
{
  "action": "compare",
  "probability": 0.7544,
  "priority": true,
  "contributions": [0.6091, 1.1103, 0.9121, 0.4761],
  "reviewed_debits": 2,
  "likely_payments": 1,
  "estimated_vnd": 403000,
  "matches_scenario": true
}
```


**Hãy thử thay đổi số tiền viện phí.** Tổng chi phí ước tính sẽ thay đổi, còn xác suất yêu cầu so sánh vẫn là 75,4%. Nếu đặt `coverage` thành `unknown`, API yêu cầu xác nhận thông tin bảo hiểm. Nếu đặt `consent` thành `false`, cả hai mô hình đều dừng xử lý.

| Phương thức | Đường dẫn | Kết quả |
| --- | --- | --- |
| GET | `/health` | Trạng thái dịch vụ và các mô hình đã tải |
| POST | `/review` | Xử lý thông tin bảo hiểm và phân loại [một giao dịch](examples/review.json) nếu có |
| POST | `/review/history` | Phân tích tối đa 500 giao dịch và kiểm tra ba điều kiện |
| GET | `/openapi.json` | Đặc tả API ở định dạng JSON |

[Các trường dữ liệu và quy tắc kiểm tra đầu vào →](docs/PROJECT.vi.md)

## Kết quả kiểm thử

Dự án chọn ngưỡng phân loại trên tập xác thực, sau đó đánh giá trên một nhóm khách hàng mô phỏng ở thời điểm muộn hơn.

| Mô hình | Số mẫu kiểm thử | ROC AUC | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Phân loại giao dịch y tế | 19.222 | 0,987 | 96,0% | 85,3% | 0,904 |
| Dự đoán yêu cầu so sánh | 995 | 0,815 | 36,1% | 70,9% | 0,479 |

![Mô hình giao dịch đạt precision 96,0% và recall 85,3%. Mô hình dự đoán yêu cầu so sánh đạt precision 36,1% và recall 70,9%.](docs/performance-vi.png)

**Hạn chế lớn nhất là số dự đoán nhầm.** Trong 310 khách hàng được dự đoán sẽ yêu cầu so sánh, chỉ có 112 người thực sự yêu cầu trong mô phỏng. Các kết quả này chưa cho biết mô hình sẽ hoạt động ra sao tại một ngân hàng thực tế.

[Xem các chỉ số](reports/metrics.json) · [Phân tích sai số](docs/PROJECT.vi.md)

## Tái lập kết quả

Sử dụng môi trường Python 3.12 đã tạo ở trên. Chạy các lệnh sau tại thư mục gốc của dự án trên Windows. Trên macOS hoặc Linux, thay `.\.venv\Scripts\python.exe` bằng `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe simulate.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe batch.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```


Chương trình tạo dữ liệu lưu các tệp CSV nén trên máy. Quá trình huấn luyện ghi đè trọng số và kết quả đánh giá. Bước xử lý hàng loạt tạo hai tệp `reports/demo_predictions.csv` và `reports/matches.csv`. Hãy khởi động lại API sau khi huấn luyện.

| Chức năng | Mã nguồn |
| --- | --- |
| Tạo dữ liệu và chia nhóm theo thời gian | [simulate.py](simulate.py) · [cohorts.py](cohorts.py) |
| Huấn luyện, chọn ngưỡng và đánh giá | [train.py](train.py) · [evaluation.py](evaluation.py) |
| Kiểm tra đầu vào và tính điểm | [schemas.py](schemas.py) · [api.py](api.py) · [scoring.py](scoring.py) |
| Tổng hợp lịch sử 90 ngày | [batch.py](batch.py) · [summary.sql](summary.sql) |
| Kiểm tra mô hình và API | [19 bài kiểm thử](tests/) |

> [!IMPORTANT]
> Chỉ chạy trên máy cá nhân với dữ liệu mô phỏng. Dịch vụ chưa xác thực người gọi API hoặc kiểm chứng sự đồng ý của khách hàng. Hệ thống không gửi tin nhắn tiếp thị, định phí hay quyết định ai được mua bảo hiểm.
