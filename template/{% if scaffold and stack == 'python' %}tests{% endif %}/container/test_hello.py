from conftest import GREETING, Product


def test_hello_answers_the_greeting(product: Product) -> None:
    assert product.get("/hello") == (200, GREETING)
