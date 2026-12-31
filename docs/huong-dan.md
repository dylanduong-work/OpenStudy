# Dùng OpenStudy

[Học thử ngay trên trình duyệt](https://dylanduong-work.github.io/OpenStudy/) với bài mẫu dài 41 giây, 5 slide và 5 thẻ. Để nhập bài giảng riêng, dùng AI trên máy, lưu lịch ôn và xuất Anki, hãy [tải OpenStudy v0.1.0](https://github.com/dylanduong-work/OpenStudy/releases/download/v0.1.0/OpenStudy-v0.1.0.zip) và giải nén.

Cài Python 3.11 trở lên. Mở **OpenStudy.command** trên Mac hoặc **OpenStudy.cmd** trên Windows. Trên Linux, mở Terminal trong thư mục dự án và chạy `python3 start.py`. Lần đầu cần mạng để cài thư viện. Đợi trình duyệt mở [thư viện trên máy](http://127.0.0.1:8765). Giữ cửa sổ Terminal mở trong lúc học. Khi muốn dừng, nhấn Control-C trong cửa sổ đó.

## Thử trong một phút

1. Mở bài **How memory works** và bấm vào mốc thời gian của một ghi chú để nghe lại.
2. Tự trả lời câu hỏi rồi bấm **Show answer** để xem câu hỏi, đáp án và toàn bộ đoạn trích trên cùng một thẻ. Nếu cần, sửa câu hỏi hoặc đáp án cho phù hợp với nguồn.
3. Bấm **Answer matches source** khi đã đối chiếu và thấy đáp án phù hợp với nguồn. Bấm **Undo source check** để bỏ trạng thái đã duyệt. Sửa thẻ cũng sẽ hủy trạng thái này.
4. Chọn **Study due** để ôn. Tự nhớ đáp án trước khi bấm **Show answer**. Chọn **Again** nếu quên, **Hard** nếu nhớ khó khăn, **Good** nếu nhớ đúng hoặc **Easy** nếu nhớ ngay.
5. Mở **Export** để tải ghi chú Markdown hoặc bộ thẻ Anki. Chỉ những thẻ đã duyệt mới được xuất sang Anki. Trong Anki, chọn **File → Import** rồi mở tệp `.apkg`. Với FFmpeg, các thẻ từ đoạn ghi âm ngắn có thể kèm cả âm thanh.

Trên [điện thoại](workspace-mobile.png) và máy tính, dùng thanh **Slides**, **Notes**, **Flashcards** để chuyển nhanh giữa các phần. Các vạch trên sóng âm đánh dấu lúc bắt đầu từng slide. Thanh phía trên thẻ cho biết bạn đã đối chiếu bao nhiêu đáp án với nguồn. Nút đổi giao diện trên thanh công cụ cho phép chọn [chế độ tối](workspace-dark.png) hoặc sáng. Trình duyệt sẽ nhớ lựa chọn của bạn.

## Lịch ôn trên máy

Khi chưa đối chiếu thẻ nào, mở **Study due** trong bài mẫu rồi chọn **Check 5 cards** để chuyển đến câu hỏi đầu tiên. **Source-checked** đếm số thẻ đã đối chiếu với nguồn. Chỉ khi bạn tự chấm mức nhớ thì ứng dụng mới lên lịch ôn tiếp theo.

**Study due** gom các thẻ đã đối chiếu nguồn của mọi bài. Thẻ tới hạn được xếp trước thẻ mới. Sau mỗi lượt tự chấm, FSRS tính mốc ôn tiếp theo. Khi hết thẻ đến hạn, ứng dụng hiển thị thời điểm quay lại nếu có thẻ đã lên lịch.

**Undo source check** tạm ngưng thẻ và giữ lịch cũ. Nếu sửa nội dung thẻ, lịch ôn của thẻ đó sẽ bắt đầu lại khi bạn duyệt lại. Bạn có thể ôn ngay trong OpenStudy. Xuất sang Anki là tùy chọn và không chuyển lịch ôn.

## Bật xử lý âm thanh và AI

Bài mẫu có sẵn, dùng được ngay khi cài xong phần cơ bản. Để thêm tính năng, dừng ứng dụng rồi chạy một trong các lệnh sau trong thư mục dự án. Trên Windows thay `python3` bằng `py`.

| Lệnh | Tính năng |
| --- | --- |
| `python3 start.py --speech` | Chép âm bằng Whisper Tiny và đồng bộ slide của bạn |
| `python3 start.py --questions` | Tạo câu hỏi bằng Qwen3 4B |
| `python3 start.py --all` | Cài cả hai |

Cần mạng khi tải mô hình lần đầu. Sau đó mở ứng dụng như bình thường để học ngoại tuyến. Trình cài Qwen tự cài llama.cpp trên Mac Apple Silicon. Trên máy khác, xem [cách cấu hình mô hình](../README.md#local-reasoning-questions).

## Tạo bài tiếng Việt

Chọn **New lecture → Paste text**. Dán đoạn sau, giữ dòng trống giữa các ý rồi bấm **Create lecture**.

> Đệ quy là kỹ thuật giải bài toán bằng cách gọi lại chính hàm đang thực hiện trên một bài toán nhỏ hơn.
>
> Điều kiện dừng là trường hợp hàm trả về kết quả trực tiếp mà không gọi đệ quy thêm.
>
> Ngăn xếp lời gọi là vùng lưu trạng thái của các hàm chưa thực hiện xong.

Bạn có thể dùng PDF có lớp chữ, tệp văn bản, phụ đề SRT hoặc VTT, bản ghi âm và video. Nếu dùng riêng một PDF để tạo thẻ, tệp cần có lớp chữ. Với video, ưu tiên MP4 chứa H.264 và AAC để phát trực tiếp trong trình duyệt.

## Đồng bộ slide với bản ghi âm

1. Chọn **New lecture**, chọn tệp âm thanh hoặc video rồi thêm PDF vào **Slides PDF**. Với bài đã nhập, chọn **Attach slides**. Có thể thử [slide mẫu](../demo/slides.pdf) trên bài **How memory works**.
2. Nhấn phát để xem slide đổi theo lời giảng. Bấm vào một trang để tua đến mốc tương ứng. Tua lùi cũng đổi trang.
3. Nếu slide đổi sớm hoặc muộn, mở **Edit sync**, nhập thời điểm bắt đầu tính bằng giây rồi lưu. Ví dụ, 1 phút 12 giây là 72 giây.

Ứng dụng dò các từ trùng giữa lời giảng và chữ trên slide theo thứ tự trang. Mốc **Estimated** là ước lượng. Hãy kiểm tra kỹ slide chỉ có ảnh, bài giảng nhảy trang hoặc dùng ngôn ngữ khác với slide. Mỗi trang có một mốc bắt đầu. Thay PDF bằng **Replace slides** sẽ đặt lại các mốc đã sửa. PDF phải mở được mà không cần mật khẩu, tối đa 120 trang và 32 MiB.

## Tạo câu hỏi chuyên sâu

Mở bài học, bấm **Generate deep questions**, chọn **Tiếng Việt** và số câu từ 1 đến 5 rồi bấm **Generate**. Thử trả lời trước khi lật thẻ. Đọc đoạn trích trên thẻ để kiểm tra lập luận của mô hình rồi mới bấm **Answer matches source**. Mô hình có thể suy luận sai ngay cả khi trích đúng văn bản.

Khi tạo câu hỏi, mô hình chạy trên máy, lấy mẫu tối đa 16 đoạn nguồn và 5 slide. Bài dài có thể còn phần chưa được hỏi.

## Dữ liệu và giới hạn

- Giao diện tiếng Anh. OpenStudy nhận dạng giọng nói bằng Whisper Tiny và dùng quy tắc để tạo thẻ ban đầu. Qwen chỉ chạy khi bạn yêu cầu thêm câu hỏi. Hãy kiểm tra lại thuật ngữ, con số và dấu tiếng Việt.
- Thư viện nằm trong `.data/`, chưa mã hóa. Để sao lưu, tắt ứng dụng rồi sao chép toàn bộ thư mục này. Không chia sẻ thư mục đó cùng mã nguồn.
- Nếu đã xóa bài mẫu, có thể nhập lại `demo/lecture.mp3` để tạo thẻ tự động. Thẻ được tạo lại sẽ khác bộ câu hỏi mẫu biên soạn sẵn.
- Nếu chuyển sang máy khác, xem [hướng dẫn cài đặt](../README.md) để cài thư viện và mô hình.
