"""
Cấu trúc tự cài đặt 2:Max-Heap ưu tiên đơn hàng cho MC2
Thứ tự ưu tiên:priority level  giảm dần-> deadline sớm nhất -> created_time sớm nhất -> order_id tăng dần
"""
class OrderPriorityHeap:
  #Khởi tạo một hàng đợi ưu tiên(Max heap) rỗng
    def __init__(self):
        self.heap=[]
  #Hoán đổi vị trí 2 phần tử tại chỉ số i và j trong heap 
    def swap(self,i,j):
        self.heap[i],self.heap[j]=self.heap[j] , self.heap[i]
  #Đẩy phần từ có chỉ số idx lên trên để duy trì tính chất của max heap
    def sift_up(self,idx):
        while idx>0:
            parent=(idx-1)//2
            if(self.heap[idx].has_higher_priority_than(self.heap[parent])):
                self.swap(idx,parent)
                idx=parent
            else:
                break
   #Đẩy phần tử có chỉ số idx xuống dưới để duy trì tính chất của max heap
    def sift_down(self,idx):
        while True:
            best=idx
            left=2*idx+1
            right=2*idx+2
            if(left<len(self.heap) and self.heap[left].has_higher_priority_than(self.heap[best])):
                best=left
            if(right<len(self.heap) and self.heap[right].has_higher_priority_than(self.heap[best])):
                best=right
            if(best!=idx):
                self.swap(idx,best)
                idx=best
            else:
                break
    #Thêm một đơn hàng mới vào heap("Chỉ nhận đơn hàng "Đang chờ xử lý")
    def push(self,order):
        if order.status !="Đang chờ xử lý":
            return False
        else:
            self.heap.append(order)
            self.sift_up(len(self.heap)-1)
            return True
    #Lấy đơn hàng và cập nhật trạng thái đơn hàng có mức độ ưu tiên cao nhất(Bỏ qua các đơn đã hủy/đã xử lý)
    def pop_highest_priority(self):
        while(len(self.heap)!=0):
            best=self.heap[0]
            last=self.heap.pop()
            if len(self.heap)!=0:
                self.heap[0]=last
                self.sift_down(0)
            if best.status =="Đang chờ xử lý":
                best.status="Đã xử lý"
                return best
        return None
      def __len__(self):
        return len(self.heap)
