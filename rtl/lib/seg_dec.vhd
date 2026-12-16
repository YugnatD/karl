-- Entier 16 bits signe -> 4 chiffres decimaux sans zeros de tete (code F : signe moins). Conversion en continu.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity seg_dec is
  port (clk : in std_logic; v : in std_logic_vector(15 downto 0); on_i : in std_logic; digits : out std_logic_vector(15 downto 0); dig_on : out std_logic_vector(3 downto 0));
end entity;
architecture rtl of seg_dec is signal x : unsigned(15 downto 0) := (others => '0'); signal b : unsigned(15 downto 0) := (others => '0'); signal n : natural range 0 to 17 := 0; signal neg : std_logic := '0'; begin
  process (clk) variable c : unsigned(15 downto 0); variable e : std_logic_vector(3 downto 0); begin if rising_edge(clk) then
    if n = 0 then neg <= v(15); x <= unsigned(abs signed(v)); b <= (others => '0'); n <= 1;
    elsif n <= 16 then
      c := b; for d in 0 to 3 loop if c(4*d+3 downto 4*d) >= 5 then c(4*d+3 downto 4*d) := c(4*d+3 downto 4*d) + 3; end if; end loop;
      b <= c(14 downto 0) & x(15); x <= x(14 downto 0) & '0'; n <= n + 1;
    else
      n <= 0; c := b; e := "0001"; for d in 1 to 3 loop if b(15 downto 4*d) /= 0 then e(d) := '1'; end if; end loop;
      if neg = '1' then for d in 3 downto 1 loop if e(d) = '0' and e(d-1) = '1' then c(4*d+3 downto 4*d) := x"F"; e(d) := '1'; exit; end if; end loop; end if;
      digits <= std_logic_vector(c); dig_on <= e; if on_i = '0' then dig_on <= "0000"; end if;
    end if;
  end if; end process;
end architecture;
