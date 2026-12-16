-- y[r] = somme_g scale[r,g] * somme_{c<32} w[r,g,c] * x[32g+c], exact sur 32 bits.
-- Flux par groupe : 16 octets de poids int4 (quartet haut = colonne paire) puis 1 octet d'echelle int8. Lignes l'une apres l'autre.
-- x est lu dans une memoire synchrone (donnee 1 cycle apres x_addr). Debit : 1 poids par cycle.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity matvec is
  port (clk : in std_logic; start : in std_logic;
        groups : in unsigned(4 downto 0);            -- colonnes / 32 (1 a 31)
        rows   : in unsigned(9 downto 0);
        busy   : out std_logic;
        s_data : in std_logic_vector(7 downto 0); s_valid : in std_logic; s_ready : out std_logic;
        x_addr : out unsigned(9 downto 0); x_data : in signed(11 downto 0);
        y_data : out signed(31 downto 0); y_valid : out std_logic);
end entity;
architecture rtl of matvec is
  signal run, low : std_logic := '0';
  signal byte_i : unsigned(4 downto 0) := (others => '0');       -- 0..15 poids, 16 echelle
  signal g : unsigned(4 downto 0) := (others => '0');
  signal r : unsigned(9 downto 0) := (others => '0');
  signal nib_v, nib_f : std_logic := '0';
  signal nib : signed(3 downto 0) := (others => '0');
  signal sc : signed(7 downto 0) := (others => '0');
  signal sv, sf, sl : std_logic_vector(6 downto 0) := (others => '0');
  signal p1, p2 : signed(47 downto 0);
  signal take : std_logic;
begin
  busy <= run or sl(0) or sl(1) or sl(2) or sl(3) or sl(4) or sl(5);
  -- Un octet de poids dure 2 cycles : quartet haut puis bas ; l'octet est consomme au second
  s_ready <= run and (low or byte_i(4));
  take <= s_valid and run;
  x_addr <= g & byte_i(3 downto 0) & low;
  process (clk) begin
    if rising_edge(clk) then
      nib_v <= '0';
      sv <= sv(5 downto 0) & '0'; sf <= sf(5 downto 0) & '0'; sl <= sl(5 downto 0) & '0';
      if take = '1' then
        if byte_i(4) = '0' then
          nib_v <= '1'; low <= not low; nib_f <= '0';
          if byte_i = 0 and low = '0' then nib_f <= '1'; end if;
          if low = '0' then nib <= signed(s_data(7 downto 4)); else nib <= signed(s_data(3 downto 0)); byte_i <= byte_i + 1; end if;
        else
          sc <= signed(s_data); sv(0) <= '1'; byte_i <= (others => '0');
          if g = 0 then sf(0) <= '1'; end if;
          if g = groups - 1 then
            g <= (others => '0'); sl(0) <= '1'; r <= r + 1;
            if r = rows - 1 then run <= '0'; end if;
          else g <= g + 1; end if;
        end if;
      end if;
      if start = '1' then run <= '1'; low <= '0'; byte_i <= (others => '0'); g <= (others => '0'); r <= (others => '0'); end if;
    end if;
  end process;
  -- p1 (somme du groupe) est stable de sv(2) a sv(3)
  u1 : entity work.dsp_macc port map (clk => clk, valid => nib_v, first => nib_f, a => resize(x_data, 25), b => resize(nib, 18), p => p1);
  u2 : entity work.dsp_macc port map (clk => clk, valid => sv(2), first => sf(2), a => p1(24 downto 0), b => resize(sc, 18), p => p2);
  y_data <= p2(31 downto 0); y_valid <= sl(5);
end architecture;
