#include "stdafx.h"
#include "Magic.h"
#include "Enemy.h"
#include"ScoreManager.h"
#include"Game.h"


namespace
{
	const float FX_SCALE = 30.0f;

	// ステージ(静的なメッシュ)にだけ当たるスイープ判定用のコールバック。
	// キャラクター(プレイヤー・敵のカプセル)と、トリガー用のコリジョンは無視する。
	// 敵との当たり判定は Magic::Update の距離チェックで別に行っている。
	struct StageSweepResult : public btCollisionWorld::ClosestConvexResultCallback
	{
		StageSweepResult(const btVector3& from, const btVector3& to)
			: btCollisionWorld::ClosestConvexResultCallback(from, to) {}

		btScalar addSingleResult(btCollisionWorld::LocalConvexResult& convexResult, bool normalInWorldSpace) override
		{
			const btCollisionObject* obj = convexResult.m_hitCollisionObject;
			if (obj->getUserIndex() == enCollisionAttr_Character	// キャラクターは無視
				|| !obj->hasContactResponse())						// トリガーは無視
			{
				return 1.0f;
			}
			return btCollisionWorld::ClosestConvexResultCallback::addSingleResult(convexResult, normalInWorldSpace);
		}
	};
}

bool Magic::Start()
{
	m_effect = NewGO<EffectEmitter>(0);
	m_effect->Init(effect_FireBall);
	m_effect->SetScale({ FX_SCALE, FX_SCALE, FX_SCALE });
	m_effect->SetPosition(m_position);
	m_effect->Play();
	//m_modelRender.Init("Assets/modelData/magic1.tkm");
	//m_modelRender.SetShadowCasterFlag(false);

	return true;
}

Magic::~Magic()
{
	if (m_effect != nullptr)
	{
		m_effect->Stop();
	}
}

void Magic::Update()
{
	Game* game = FindGO<Game>("game");
	if (game != nullptr && game->IsTimeStopped()) return;

	float dt = g_gameTime->GetFrameDeltaTime();
	Vector3 nextPos = m_position + m_direction * m_speed * dt;


	//ステージ(壁・床)との当たり判定。
	//1フレームで約25進むので、移動前→移動後の間を球でなぞって調べる(薄い壁のすり抜け防止)。
	Vector3 hitPos;
	if (CheckHitStage(m_position, nextPos, hitPos))
	{
		m_position = hitPos;	//壁に当たった位置で爆発させる
		m_isHit = true;
	}
	else
	{
		m_position = nextPos;
	}

	m_effect->SetPosition(m_position);
	//m_modelRender.SetPosition(m_position);
	//m_modelRender.Update();

	//敵との当たり判定
	QueryGOs<Enemy>("enemy", [&](Enemy* enemy)
		{
			if (enemy->IsDead()) return true;
			//Vector3 diff = enemy->GetPosition() - m_position;
			Vector3 center = enemy->GetBodyCenter();
			Vector3 diff = center - m_position;
			if (diff.Length() < enemy->GetBodyRadius())
			{
				m_isHit = true;

				return false;
			}
			return true;
		});

	if (m_position.y <= 0.0f)
	{
		m_isHit = true;
	}

	m_lifeTimer += dt;

	if (m_isHit or m_lifeTimer > 3.0f)
	{
		Explode();
		m_effect->Stop();
		m_effect = nullptr;
		DeleteGO(this);
	}


}


bool Magic::CheckHitStage(const Vector3& from, const Vector3& to, Vector3& hitPos) const
{
	if ((to - from).LengthSq() < 0.0001f)
	{
		return false;
	}

	btSphereShape sphere(m_collisionRadius);

	btTransform start, end;
	start.setIdentity();
	end.setIdentity();
	start.setOrigin(btVector3(from.x, from.y, from.z));
	end.setOrigin(btVector3(to.x, to.y, to.z));

	StageSweepResult result(start.getOrigin(), end.getOrigin());
	PhysicsWorld::GetInstance()->ConvexSweepTest(&sphere, start, end, result);

	if (!result.hasHit())
	{
		return false;
	}

	//当たった瞬間の球の中心位置(壁の手前)を返す。
	hitPos.Lerp(result.m_closestHitFraction, from, to);
	return true;
}


void Magic::Explode()
{
	ScoreManager* score = FindGO<ScoreManager>("scoreManager");

	// 半径内の敵にダメージ
	QueryGOs<Enemy>("enemy", [&](Enemy* enemy)
		{
			if (enemy->IsDead()) return true;

			Vector3 center = enemy->GetBodyCenter();
			Vector3 diff = center - m_position;

			if (diff.Length() <= m_explodeRadius) {
				enemy->Damage(m_explodeDamage);
				if (score != nullptr) {
					score->AddMagicExp(ScoreManager::MAGIC_EXP_HIT);
				}
			}
			return true;                             // false にせず最後まで調べる
		});

	// 爆発エフェクト(範囲の大きさに合わせて大きめに)
	const float hitScale = m_explodeRadius / 3.3f;   // FireHit の見た目の半径 ≒ 3.3 × スケール
	EffectEmitter* hit = NewGO<EffectEmitter>(0);
	hit->Init(effect_FireHit);
	hit->SetScale({ hitScale, hitScale, hitScale });
	hit->SetPosition(m_position);
	hit->Play();
}


void Magic::Render(RenderContext& rc)
{
	//m_modelRender.Draw(rc);
}
