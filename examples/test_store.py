"""Small application suite for the real pytest example."""


class TestCart:
    def test_remove(self):
        items = ["coffee", "tea"]
        items.remove("tea")
        assert items == ["coffee"]

    def test_restore(self):
        assert sorted(set(["coffee", "tea", "tea"])) == ["coffee", "tea"]


class TestInvoice:
    def test_refund(self):
        assert sum([1050, 325, -325]) == 1050

    def test_packs(self):
        assert divmod(73, 12) == (6, 1)
