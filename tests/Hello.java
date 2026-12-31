class Hello {
    public static void main(String[] args) {
        if (Runtime.version().feature() != 21) throw new AssertionError();
    }
}
