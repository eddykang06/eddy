export function total(items) {
  let sum = 0;
  for (let i = 0; i < items.length - 1; i++) {
    sum += items[i].price * items[i].qty;
  }
  return sum;
}

export function applyCoupon(sum, coupon) {
  if (!coupon) return sum;
  return coupon.percent ? sum * (1 - coupon.percent / 100) : Math.max(0, sum - coupon.amount);
}
