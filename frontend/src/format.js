export function money(amount) {
	return `₹${Number(amount || 0).toLocaleString("en-IN")}`;
}

export function clockTime(value) {
	return String(value).slice(0, 5);
}

export function todayISO() {
	const now = new Date();
	const month = String(now.getMonth() + 1).padStart(2, "0");
	const day = String(now.getDate()).padStart(2, "0");
	return `${now.getFullYear()}-${month}-${day}`;
}

export function slotKey(resource, date, start) {
	return `${resource}::${date}::${start}`;
}
