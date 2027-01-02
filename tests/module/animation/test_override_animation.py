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
        anim = AnimationA2(self)
        anim.override_args = args
        anim.override_kwargs = kwargs
        return anim


class MobjectB(MobjectA):
    pass


class MobjectC(MobjectB):
    @override_animation(AnimationA1)
    def anim_a1(self):
        return AnimationA3(self)


class MobjectX(Mobject):
    @override_animation(AnimationB1)
    def animation(self):
        return AnimationA2(self)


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

    assert animA.override_args == args
    assert animA.override_kwargs == kwargs


def test_differently_named_subclass_override():
    class MobjectB2(MobjectA):
        @override_animation(AnimationA1)
        def anim_a1_different_name(self):
            return AnimationA3(self)

    assert type(AnimationA1(MobjectA())) is AnimationA2
    assert type(AnimationA1(MobjectB2())) is AnimationA3


def test_multi_animation_override_exception():
    previous_registrations = dict(AnimationA1._override_dispatcher.registry)
    with pytest.raises(MultiAnimationOverrideException):

        class MobjectWithDuplicateOverrides(Mobject):
            @override_animation(AnimationA1)
            def first(self):
                return AnimationA2(self)

            @override_animation(AnimationA1)
            def second(self):
                return AnimationA3(self)

    assert dict(AnimationA1._override_dispatcher.registry) == (previous_registrations)


def test_decorated_override_does_not_replace_existing_registration():
    class ExampleAnimation(Animation):
        pass

    class OtherAnimation(Animation):
        pass

    registered_classes = []

    def existing_override(mobject):
        return Animation(mobject)

    class RegistrationMixin:
        def __init_subclass__(cls, **kwargs):
            super().__init_subclass__(**kwargs)
            ExampleAnimation.register_override(cls)(existing_override)
            registered_classes.append(cls)

    with pytest.raises(MultiAnimationOverrideException):

        class ExampleMobject(Mobject, RegistrationMixin):
            @override_animation(OtherAnimation)
            def other(self):
                return Animation(self)

            @override_animation(ExampleAnimation)
            def conflicting(self):
                return Animation(self)

    registered_class = registered_classes[0]
    assert (
        ExampleAnimation._override_dispatcher.registry[registered_class]
        is existing_override
    )
    assert registered_class not in OtherAnimation._override_dispatcher.registry


def test_multiple_inherited_overrides_follow_mro():
    class ExampleAnimation(Animation):
        pass

    class FirstMobject(Mobject):
        @override_animation(ExampleAnimation)
        def first(self):
            return Animation(self, name="first")

    class SecondMobject(Mobject):
        @override_animation(ExampleAnimation)
        def second(self):
            return Animation(self, name="second")

    class FirstThenSecond(FirstMobject, SecondMobject):
        pass

    class SecondThenFirst(SecondMobject, FirstMobject):
        pass

    assert ExampleAnimation(FirstThenSecond()).name == "first"
    assert ExampleAnimation(SecondThenFirst()).name == "second"


def test_plain_mixin_override_does_not_replace_mobject_override():
    class ExampleAnimation(Animation):
        pass

    class OverrideMixin:
        @override_animation(ExampleAnimation)
        def mixin_override(self):
            return Animation(self, name="mixin")

    class BaseMobject(Mobject):
        @override_animation(ExampleAnimation)
        def base_override(self):
            return Animation(self, name="base")

    class MixinFirst(OverrideMixin, BaseMobject):
        pass

    class BaseFirst(BaseMobject, OverrideMixin):
        pass

    assert ExampleAnimation(MixinFirst()).name == "base"
    assert ExampleAnimation(BaseFirst()).name == "base"


def test_animation_inheritance():
    x = MobjectX()

    assert type(AnimationA1(x)) is AnimationA1
    assert type(AnimationB1(x)) is AnimationA2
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

    calls = []

    @ExampleAnimation.register_override(BaseMobject)
    def base_override(mobject, *args, **kwargs):
        calls.append((mobject, args, kwargs))
        return Animation(mobject, name="base")

    child = ChildMobject()
    assert ExampleAnimation(child, 1, option=2).name == "base"
    assert calls == [(child, (1,), {"option": 2})]

    @ExampleAnimation.register_override(ChildMobject)
    def child_override(mobject, *args, **kwargs):
        calls.append((mobject, args, kwargs))
        return Animation(mobject, name="child")

    assert ExampleAnimation(child, 1, option=2).name == "child"
    assert calls == [(child, (1,), {"option": 2}), (child, (1,), {"option": 2})]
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
        return Animation(mobject, name="parent")

    mob = ExampleMobject()
    assert ParentAnimation(mobject=mob).name == "parent"
    assert type(ChildAnimation(mob)) is ChildAnimation

    @ChildAnimation.register_override(ExampleMobject)
    def child_override(mobject):
        return Animation(mobject, name="child")

    assert ParentAnimation(mob).name == "parent"
    assert ChildAnimation(mob).name == "child"


def test_registered_override_for_animation_base_class():
    class ExampleMobject(Mobject):
        pass

    @Animation.register_override(ExampleMobject)
    def override(mobject):
        return AnimationA2(mobject)

    assert type(Animation(ExampleMobject())) is AnimationA2


@pytest.mark.parametrize("value", [None, "not an animation", 0])
@pytest.mark.parametrize("decorated", [False, True])
def test_invalid_override_result_raises_type_error(value, decorated):
    class ExampleAnimation(Animation):
        pass

    calls = []

    def invalid_override(mobject):
        calls.append(mobject)
        return value

    class ExampleMobject(Mobject):
        if decorated:
            override = override_animation(ExampleAnimation)(invalid_override)

    if not decorated:
        ExampleAnimation.register_override(ExampleMobject)(invalid_override)

    mob = ExampleMobject()
    with pytest.raises(
        TypeError,
        match=f"ExampleAnimation override for ExampleMobject must return an "
        f"Animation, got {type(value).__name__}",
    ):
        ExampleAnimation(mob)
    assert calls == [mob]
    assert type(ExampleAnimation(mob, use_override=False)) is ExampleAnimation
    assert calls == [mob]
    assert type(ExampleAnimation(Mobject())) is ExampleAnimation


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
            return Animation(self, name="legacy")

    class ChildMobject(LegacyMobject):
        pass

    @ExampleAnimation.register_override(ChildMobject)
    def registered_override(mobject):
        return Animation(mobject, name="registered")

    assert ExampleAnimation(LegacyMobject()).name == "legacy"
    assert ExampleAnimation(ChildMobject()).name == "registered"
    assert (
        type(ExampleAnimation(ChildMobject(), use_override=False)) is ExampleAnimation
    )


def test_registered_override_replaces_inherited_legacy_override():
    class ExampleAnimation(Animation):
        pass

    class LegacyMobject(Mobject):
        @override_animation(ExampleAnimation)
        def override(self):
            return Animation(self, name="legacy")

    class ChildMobject(LegacyMobject):
        pass

    @ExampleAnimation.register_override(LegacyMobject)
    def replacement(mobject):
        return Animation(mobject, name="replacement")

    assert ExampleAnimation(LegacyMobject()).name == "replacement"
    assert ExampleAnimation(ChildMobject()).name == "replacement"


def test_decorated_override_takes_precedence_when_more_specific():
    class ExampleAnimation(Animation):
        pass

    class ParentMobject(Mobject):
        pass

    @ExampleAnimation.register_override(ParentMobject)
    def parent_override(mobject):
        return Animation(mobject, name="registered")

    class ChildMobject(ParentMobject):
        @override_animation(ExampleAnimation)
        def override(self):
            return Animation(self, name="decorated")

    assert ExampleAnimation(ParentMobject()).name == "registered"
    assert ExampleAnimation(ChildMobject()).name == "decorated"


def test_shadowing_decorated_method_keeps_registered_override():
    class ExampleAnimation(Animation):
        pass

    class ParentMobject(Mobject):
        @override_animation(ExampleAnimation)
        def override(self):
            return Animation(self, name="parent")

    class ChildMobject(ParentMobject):
        def override(self):
            return "not registered"

    assert ExampleAnimation(ChildMobject()).name == "parent"


def test_programmatic_override_inherits():
    class ExampleAnimation(Animation):
        pass

    class ParentMobject(Mobject):
        pass

    class ChildMobject(ParentMobject):
        pass

    def override(mobject):
        return Animation(mobject, name="programmatic")

    ExampleAnimation.register_override(ParentMobject)(override)
    assert ExampleAnimation(ParentMobject()).name == "programmatic"
    assert ExampleAnimation(ChildMobject()).name == "programmatic"


def test_decorated_override_in_plain_mixin_is_not_registered():
    class ExampleAnimation(Animation):
        pass

    class OverrideMixin:
        @override_animation(ExampleAnimation)
        def override(self):
            return Animation(self, name="mixin")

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
        return Animation(mobject, name="first")

    mob = ExampleMobject()
    assert ExampleAnimation(mob).name == "first"

    @ExampleAnimation.register_override(ExampleMobject)
    def second_override(mobject):
        return Animation(mobject, name="second")

    assert ExampleAnimation(mob).name == "second"
    with pytest.raises(TypeError, match="Mobject types"):
        ExampleAnimation.register_override(int)
