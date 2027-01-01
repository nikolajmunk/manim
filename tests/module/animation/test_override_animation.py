from __future__ import annotations

import pytest

from manim import (
    Animation,
    AnimationGroup,
    Create,
    FadeIn,
    ManimBanner,
    Mobject,
    Square,
    override_animation,
)
from manim.utils.exceptions import MultiAnimationOverrideException


class AnimationA1(Animation):
    pass


class AnimationA2(Animation):
    pass


class AnimationA3(Animation):
    pass


class AnimationB1(AnimationA1):
    pass


class AnimationC1(AnimationB1):
    pass


class AnimationX(Animation):
    pass


class MobjectA(Mobject):
    @override_animation(AnimationA1)
    def anim_a1(self):
        return AnimationA2(self)

    @override_animation(AnimationX)
    def anim_x(self, *args, **kwargs):
        return args, kwargs


class MobjectB(MobjectA):
    pass


class MobjectC(MobjectB):
    @override_animation(AnimationA1)
    def anim_a1(self):
        return AnimationA3(self)


class MobjectX(Mobject):
    @override_animation(AnimationB1)
    def animation(self):
        return "Overridden"


def test_mobject_inheritance():
    mob = Mobject()
    a = MobjectA()
    b = MobjectB()
    c = MobjectC()

    assert type(AnimationA1(mob)) is AnimationA1
    assert type(AnimationA1(a)) is AnimationA2
    assert type(AnimationA1(b)) is AnimationA2
    assert type(AnimationA1(c)) is AnimationA3


def test_arguments():
    a = MobjectA()
    args = (1, "two", {"three": 3}, ["f", "o", "u", "r"])
    kwargs = {"test": "manim", "keyword": 42, "arguments": []}
    animA = AnimationX(a, *args, **kwargs)

    assert animA[0] == args
    assert animA[1] == kwargs


def test_differently_named_subclass_override():
    class MobjectB2(MobjectA):
        @override_animation(AnimationA1)
        def anim_a1_different_name(self):
            return AnimationA3(self)

    assert type(AnimationA1(MobjectA())) is AnimationA2
    assert type(AnimationA1(MobjectB2())) is AnimationA3


def test_multi_animation_override_exception():
    previous_registrations = dict(AnimationA1._animation_override_dispatcher.registry)
    with pytest.raises(MultiAnimationOverrideException):

        class MobjectWithDuplicateOverrides(Mobject):
            @override_animation(AnimationA1)
            def first(self):
                pass

            @override_animation(AnimationA1)
            def second(self):
                pass

    assert dict(AnimationA1._animation_override_dispatcher.registry) == (
        previous_registrations
    )


def test_multiple_inherited_overrides_follow_mro():
    class ExampleAnimation(Animation):
        pass

    class FirstMobject(Mobject):
        @override_animation(ExampleAnimation)
        def first(self):
            return "first"

    class SecondMobject(Mobject):
        @override_animation(ExampleAnimation)
        def second(self):
            return "second"

    class FirstThenSecond(FirstMobject, SecondMobject):
        pass

    class SecondThenFirst(SecondMobject, FirstMobject):
        pass

    assert ExampleAnimation(FirstThenSecond()) == "first"
    assert ExampleAnimation(SecondThenFirst()) == "second"


def test_plain_mixin_override_does_not_replace_mobject_override():
    class ExampleAnimation(Animation):
        pass

    class OverrideMixin:
        @override_animation(ExampleAnimation)
        def mixin_override(self):
            return "mixin"

    class BaseMobject(Mobject):
        @override_animation(ExampleAnimation)
        def base_override(self):
            return "base"

    class MixinFirst(OverrideMixin, BaseMobject):
        pass

    class BaseFirst(BaseMobject, OverrideMixin):
        pass

    assert ExampleAnimation(MixinFirst()) == "base"
    assert ExampleAnimation(BaseFirst()) == "base"


def test_animation_inheritance():
    x = MobjectX()

    assert type(AnimationA1(x)) is AnimationA1
    assert AnimationB1(x) == "Overridden"
    assert type(AnimationC1(x)) is AnimationC1


def test_builtin_decorated_override():
    assert isinstance(Create(ManimBanner()), AnimationGroup)


def test_registered_override_dispatch_and_arguments():
    class ExampleAnimation(Animation):
        pass

    class BaseMobject(Mobject):
        pass

    class ChildMobject(BaseMobject):
        pass

    @ExampleAnimation.register_override(BaseMobject)
    def base_override(mobject, *args, **kwargs):
        return mobject, args, kwargs

    child = ChildMobject()
    assert ExampleAnimation(child, 1, option=2) == (child, (1,), {"option": 2})

    @ExampleAnimation.register_override(ChildMobject)
    def child_override(mobject, *args, **kwargs):
        return "child", mobject, args, kwargs

    assert ExampleAnimation(child, 1, option=2) == ("child", child, (1,), {"option": 2})
    assert type(ExampleAnimation(Mobject())) is ExampleAnimation
    assert type(ExampleAnimation(child, use_override=False)) is ExampleAnimation


def test_registered_override_is_specific_to_animation_class():
    class ParentAnimation(Animation):
        pass

    class ChildAnimation(ParentAnimation):
        pass

    class ExampleMobject(Mobject):
        pass

    @ParentAnimation.register_override(ExampleMobject)
    def parent_override(mobject):
        return "parent"

    mob = ExampleMobject()
    assert ParentAnimation(mobject=mob) == "parent"
    assert type(ChildAnimation(mob)) is ChildAnimation

    @ChildAnimation.register_override(ExampleMobject)
    def child_override(mobject):
        return "child"

    assert ParentAnimation(mob) == "parent"
    assert ChildAnimation(mob) == "child"


def test_registered_override_for_animation_base_class():
    class ExampleMobject(Mobject):
        pass

    @Animation.register_override(ExampleMobject)
    def override(mobject):
        return None

    assert Animation(ExampleMobject()) is None


def test_registered_override_with_builtin_animations():
    class ExampleSquare(Square):
        pass

    @FadeIn.register_override(ExampleSquare)
    def override(square, **kwargs):
        return Create(square, **kwargs)

    square = ExampleSquare()
    anim = FadeIn(square, run_time=2)
    assert type(anim) is Create
    assert anim.mobject is square
    assert anim.run_time == 2
    assert type(FadeIn(square, use_override=False)) is FadeIn


def test_registered_override_takes_precedence_when_more_specific():
    class ExampleAnimation(Animation):
        pass

    class LegacyMobject(Mobject):
        @override_animation(ExampleAnimation)
        def override(self):
            return "legacy"

    class ChildMobject(LegacyMobject):
        pass

    @ExampleAnimation.register_override(ChildMobject)
    def registered_override(mobject):
        return "registered"

    assert ExampleAnimation(LegacyMobject()) == "legacy"
    assert ExampleAnimation(ChildMobject()) == "registered"
    assert (
        type(ExampleAnimation(ChildMobject(), use_override=False)) is ExampleAnimation
    )


def test_registered_override_replaces_inherited_legacy_override():
    class ExampleAnimation(Animation):
        pass

    class LegacyMobject(Mobject):
        @override_animation(ExampleAnimation)
        def override(self):
            return "legacy"

    class ChildMobject(LegacyMobject):
        pass

    @ExampleAnimation.register_override(LegacyMobject)
    def replacement(mobject):
        return "replacement"

    assert ExampleAnimation(LegacyMobject()) == "replacement"
    assert ExampleAnimation(ChildMobject()) == "replacement"


def test_decorated_override_takes_precedence_when_more_specific():
    class ExampleAnimation(Animation):
        pass

    class ParentMobject(Mobject):
        pass

    @ExampleAnimation.register_override(ParentMobject)
    def parent_override(mobject):
        return "registered"

    class ChildMobject(ParentMobject):
        @override_animation(ExampleAnimation)
        def override(self):
            return "decorated"

    assert ExampleAnimation(ParentMobject()) == "registered"
    assert ExampleAnimation(ChildMobject()) == "decorated"


def test_shadowing_decorated_method_keeps_registered_override():
    class ExampleAnimation(Animation):
        pass

    class ParentMobject(Mobject):
        @override_animation(ExampleAnimation)
        def override(self):
            return "parent"

    class ChildMobject(ParentMobject):
        def override(self):
            return "not registered"

    assert ExampleAnimation(ChildMobject()) == "parent"


def test_programmatic_override_inherits_and_detects_duplicates():
    class ExampleAnimation(Animation):
        pass

    class ParentMobject(Mobject):
        pass

    class ChildMobject(ParentMobject):
        pass

    def override(mobject):
        return "programmatic"

    ParentMobject.add_animation_override(ExampleAnimation, override)
    assert ExampleAnimation(ParentMobject()) == "programmatic"
    assert ExampleAnimation(ChildMobject()) == "programmatic"
    with pytest.raises(MultiAnimationOverrideException):
        ParentMobject.add_animation_override(ExampleAnimation, override)


def test_decorated_override_in_plain_mixin_is_not_registered():
    class ExampleAnimation(Animation):
        pass

    class OverrideMixin:
        @override_animation(ExampleAnimation)
        def override(self):
            return "mixin"

    class ExampleMobject(OverrideMixin, Mobject):
        pass

    class ChildMobject(ExampleMobject):
        pass

    assert type(ExampleAnimation(ExampleMobject())) is ExampleAnimation
    assert type(ExampleAnimation(ChildMobject())) is ExampleAnimation


def test_registered_override_replacement_and_invalid_type():
    class ExampleAnimation(Animation):
        pass

    class ExampleMobject(Mobject):
        pass

    @ExampleAnimation.register_override(ExampleMobject)
    def first_override(mobject):
        return "first"

    mob = ExampleMobject()
    assert ExampleAnimation(mob) == "first"

    @ExampleAnimation.register_override(ExampleMobject)
    def second_override(mobject):
        return "second"

    assert ExampleAnimation(mob) == "second"
    with pytest.raises(TypeError, match="Mobject types"):
        ExampleAnimation.register_override(int)
